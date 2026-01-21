from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
import os
import json
from dotenv import load_dotenv

from utils.llm import get_llm_response, get_llm_response_stream, get_available_providers
from utils.vector_db import (
    search_knowledge, store_knowledge, store_document, 
    store_file, get_stats
)

load_dotenv()

app = FastAPI(
    title="Jarvis Enterprise API",
    description="Production-grade AI Assistant with RAG and Voice",
    version="2.0.0"
)

# CORS middleware - allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic Models
class ChatQuery(BaseModel):
    message: str
    user_id: str = "default"
    use_rag: bool = True
    provider: Optional[str] = None  # "ollama" or "groq"


class ChatStreamQuery(BaseModel):
    message: str
    use_rag: bool = True
    provider: Optional[str] = None


class KnowledgeItem(BaseModel):
    text: str
    metadata: Optional[dict] = {}


class ChatResponse(BaseModel):
    response: str
    context_used: bool
    sources: Optional[List[dict]] = None


# Health Check
@app.get("/api/health")
async def health():
    """Health check endpoint"""
    rag_stats = get_stats()
    return {
        "status": "healthy",
        "model": os.getenv("OLLAMA_MODEL", "phi3:mini"),
        "service": "Jarvis Enterprise",
        "version": "2.0.0",
        "providers": get_available_providers(),
        "rag": rag_stats
    }


# Chat Endpoint (Non-Streaming)
@app.post("/api/chat", response_model=ChatResponse)
async def chat(query: ChatQuery):
    """
    Main chat endpoint with RAG support.
    Searches Pinecone for relevant context, then generates response using LLM.
    """
    try:
        sources = []
        
        # RAG: Search relevant knowledge from Pinecone
        if query.use_rag:
            sources = search_knowledge(query.message, top_k=5)
        
        # Generate response using LLM with context
        response = get_llm_response(
            query=query.message,
            context=sources,
            provider=query.provider
        )
        
        return ChatResponse(
            response=response,
            context_used=len(sources) > 0,
            sources=sources if sources else None
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Chat Endpoint (Streaming with SSE)
@app.post("/api/chat/stream")
async def chat_stream(query: ChatStreamQuery):
    """
    Streaming chat endpoint using Server-Sent Events.
    Returns sources first, then streams response text.
    For Groq: Uses non-streaming then simulates streaming to avoid duplication bugs.
    For Ollama: Uses native streaming.
    """
    import asyncio
    
    async def generate():
        try:
            sources = []
            
            # RAG: Search relevant knowledge
            if query.use_rag:
                sources = search_knowledge(query.message, top_k=5)
                
                # Send sources first
                yield f"data: {json.dumps({'type': 'sources', 'data': sources})}\n\n"
            
            # For Groq: Use non-streaming to avoid duplication, then simulate streaming
            if query.provider == "groq":
                full_response = get_llm_response(
                    query=query.message,
                    context=sources,
                    provider=query.provider
                )
                # Simulate streaming by sending words one at a time
                words = full_response.split()
                for i, word in enumerate(words):
                    chunk = word + (" " if i < len(words) - 1 else "")
                    yield f"data: {json.dumps({'type': 'text', 'data': chunk})}\n\n"
                    await asyncio.sleep(0.02)  # Small delay for streaming effect
            else:
                # For Ollama: Use native streaming
                for chunk in get_llm_response_stream(
                    query=query.message,
                    context=sources,
                    provider=query.provider
                ):
                    yield f"data: {json.dumps({'type': 'text', 'data': chunk})}\n\n"
            
            # Send completion signal
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    ) 


# Add text knowledge
@app.post("/api/knowledge")
async def add_knowledge(item: KnowledgeItem):
    """Add text directly to knowledge base"""
    try:
        doc_id = store_knowledge(item.text, item.metadata)
        return {
            "status": "success",
            "id": doc_id,
            "message": "Knowledge stored successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Add document with chunking
@app.post("/api/knowledge/document")
async def add_document(item: KnowledgeItem):
    """Add document with automatic chunking for better retrieval"""
    try:
        result = store_document(
            text=item.text,
            filename=item.metadata.get("filename") if item.metadata else None,
            metadata=item.metadata
        )
        return {
            "status": "success",
            **result,
            "message": f"Document stored as {result['chunks']} chunks"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Upload file
@app.post("/api/knowledge/upload")
async def upload_file(
    file: UploadFile = File(...),
    metadata: str = Form(default="{}")
):
    """Upload and process file (PDF, DOCX, TXT)"""
    try:
        # Read file content
        file_bytes = await file.read()
        
        # Parse metadata
        try:
            meta = json.loads(metadata)
        except:
            meta = {}
        
        # Store file with chunking
        result = store_file(file.filename, file_bytes, meta)
        
        return {
            "status": "success",
            **result,
            "message": f"File '{file.filename}' uploaded and processed"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Search knowledge
@app.get("/api/knowledge/search")
async def search(q: str, top_k: int = 5):
    """Search knowledge base"""
    try:
        results = search_knowledge(q, top_k)
        return {
            "query": q,
            "results": results,
            "count": len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Get RAG stats
@app.get("/api/knowledge/stats")
async def knowledge_stats():
    """Get knowledge base statistics"""
    return get_stats()


# Get available LLM providers
@app.get("/api/providers")
async def list_providers():
    """List available LLM providers"""
    return {
        "providers": get_available_providers(),
        "default": os.getenv("LLM_PROVIDER", "ollama")
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
