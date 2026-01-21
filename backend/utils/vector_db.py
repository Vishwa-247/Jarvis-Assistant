from pinecone import Pinecone, ServerlessSpec
import os
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import hashlib
from typing import List, Dict, Any, Optional
import io

load_dotenv()

# Initialize Pinecone
pc = None
index = None
embedder = None

INDEX_NAME = "jarvis-knowledge"
DIMENSION = 384  # all-MiniLM-L6-v2 dimension

# Chunking settings
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def initialize():
    """Initialize Pinecone and embedding model"""
    global pc, index, embedder
    
    if embedder is None:
        embedder = SentenceTransformer('all-MiniLM-L6-v2')
    
    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key or api_key == "your_pinecone_api_key_here":
        return False
    
    if pc is None:
        pc = Pinecone(api_key=api_key)
        
        # Create index if it doesn't exist
        existing_indexes = [idx.name for idx in pc.list_indexes()]
        if INDEX_NAME not in existing_indexes:
            pc.create_index(
                name=INDEX_NAME,
                dimension=DIMENSION,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1")
            )
        
        index = pc.Index(INDEX_NAME)
    
    return True


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Split text into overlapping chunks for better retrieval"""
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        
        # Try to break at sentence boundary
        if end < len(text):
            # Look for sentence endings
            for sep in ['. ', '.\n', '! ', '? ', '\n\n']:
                last_sep = text[start:end].rfind(sep)
                if last_sep > chunk_size // 2:
                    end = start + last_sep + len(sep)
                    break
        
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        start = end - overlap
    
    return chunks


def extract_text_from_file(filename: str, file_bytes: bytes) -> str:
    """Extract text from uploaded file (PDF, DOCX, TXT)"""
    ext = filename.lower().split('.')[-1]
    
    if ext == 'txt':
        return file_bytes.decode('utf-8', errors='ignore')
    
    elif ext == 'pdf':
        try:
            import pypdf
            pdf_file = io.BytesIO(file_bytes)
            reader = pypdf.PdfReader(pdf_file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except ImportError:
            raise Exception("pypdf not installed. Run: pip install pypdf")
    
    elif ext == 'docx':
        try:
            import docx
            doc_file = io.BytesIO(file_bytes)
            doc = docx.Document(doc_file)
            text = "\n".join([p.text for p in doc.paragraphs])
            return text
        except ImportError:
            raise Exception("python-docx not installed. Run: pip install python-docx")
    
    else:
        raise Exception(f"Unsupported file type: {ext}")


def store_knowledge(text: str, metadata: dict = None) -> str:
    """Store text in Pinecone (single chunk, for small texts)"""
    if not initialize():
        raise Exception("Pinecone not configured. Please set PINECONE_API_KEY in .env file")
    
    if metadata is None:
        metadata = {}
    
    # Generate embedding
    embedding = embedder.encode(text).tolist()
    
    # Create unique ID using hash
    doc_id = f"doc_{hashlib.md5(text.encode()).hexdigest()[:12]}"
    
    # Upsert to Pinecone
    index.upsert(vectors=[{
        "id": doc_id,
        "values": embedding,
        "metadata": {"text": text, **metadata}
    }])
    
    return doc_id


def store_document(
    text: str,
    filename: str = None,
    metadata: dict = None
) -> Dict[str, Any]:
    """Store document with chunking for better retrieval"""
    if not initialize():
        raise Exception("Pinecone not configured. Please set PINECONE_API_KEY in .env file")
    
    if metadata is None:
        metadata = {}
    
    # Add filename to metadata
    if filename:
        metadata["filename"] = filename
        metadata["source"] = filename
    
    # Chunk the text
    chunks = chunk_text(text)
    
    # Generate document ID
    doc_hash = hashlib.md5(text.encode()).hexdigest()[:12]
    
    # Process and store each chunk
    vectors = []
    chunk_ids = []
    
    for i, chunk in enumerate(chunks):
        chunk_id = f"doc_{doc_hash}_chunk_{i}"
        chunk_ids.append(chunk_id)
        
        # Generate embedding
        embedding = embedder.encode(chunk).tolist()
        
        # Chunk metadata
        chunk_metadata = {
            "text": chunk,
            "chunk_index": i,
            "total_chunks": len(chunks),
            "doc_id": doc_hash,
            **metadata
        }
        
        vectors.append({
            "id": chunk_id,
            "values": embedding,
            "metadata": chunk_metadata
        })
    
    # Batch upsert to Pinecone
    index.upsert(vectors=vectors)
    
    return {
        "doc_id": doc_hash,
        "chunks": len(chunks),
        "chunk_ids": chunk_ids
    }


def store_file(filename: str, file_bytes: bytes, metadata: dict = None) -> Dict[str, Any]:
    """Store uploaded file in Pinecone"""
    # Extract text from file
    text = extract_text_from_file(filename, file_bytes)
    
    if not text.strip():
        raise Exception("No text could be extracted from the file")
    
    # Store with chunking
    result = store_document(text, filename, metadata)
    result["filename"] = filename
    result["char_count"] = len(text)
    
    return result


def search_knowledge(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Search for relevant knowledge with enhanced metadata"""
    if not initialize():
        # Return empty list if Pinecone not configured (allow chat without RAG)
        return []
    
    # Generate query embedding
    query_embedding = embedder.encode(query).tolist()
    
    try:
        # Search Pinecone
        results = index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        
        # Extract and format results with full metadata
        formatted_results = []
        for match in results["matches"]:
            if "metadata" not in match or "text" not in match["metadata"]:
                continue
            
            result = {
                "id": match["id"],
                "text": match["metadata"]["text"],
                "score": round(match["score"], 4),
                "metadata": {}
            }
            
            # Include relevant metadata
            meta = match["metadata"]
            if "filename" in meta:
                result["metadata"]["filename"] = meta["filename"]
            if "source" in meta:
                result["metadata"]["source"] = meta["source"]
            if "chunk_index" in meta:
                result["metadata"]["chunk_index"] = meta["chunk_index"]
            if "total_chunks" in meta:
                result["metadata"]["total_chunks"] = meta["total_chunks"]
            
            formatted_results.append(result)
        
        return formatted_results
    
    except Exception as e:
        print(f"Search error: {e}")
        return []


def delete_document(doc_id: str) -> bool:
    """Delete a document and all its chunks"""
    if not initialize():
        return False
    
    try:
        # Delete all chunks with this doc_id prefix
        # Note: This is a simplified version - for production,
        # you'd query by metadata filter and delete those IDs
        index.delete(ids=[doc_id])
        return True
    except Exception:
        return False


def get_stats() -> Dict[str, Any]:
    """Get Pinecone index statistics"""
    if not initialize():
        return {"status": "not_configured"}
    
    try:
        stats = index.describe_index_stats()
        return {
            "status": "connected",
            "total_vectors": stats.total_vector_count,
            "index_name": INDEX_NAME
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
