import ollama
import os
from typing import Generator, List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# Configuration
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3:mini")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")  # "ollama" or "groq"

# Groq client (lazy initialization)
_groq_client = None

def get_groq_client():
    """Get or create Groq client"""
    global _groq_client
    if _groq_client is None and GROQ_API_KEY:
        try:
            from groq import Groq
            _groq_client = Groq(api_key=GROQ_API_KEY)
        except ImportError:
            print("Groq not installed. Run: pip install groq")
    return _groq_client


def build_prompt_with_context(query: str, context: List[Dict[str, Any]] = None) -> tuple:
    """Build system prompt and user prompt with RAG context"""
    
    if context and len(context) > 0:
        # Format context with source citations
        context_parts = []
        for i, item in enumerate(context):
            source_info = ""
            if "metadata" in item:
                meta = item["metadata"]
                if "filename" in meta:
                    source_info = f" (Source: {meta['filename']})"
                elif "source" in meta:
                    source_info = f" (Source: {meta['source']})"
            
            context_parts.append(f"[{i+1}]{source_info}:\n{item['text']}")
        
        context_text = "\n\n".join(context_parts)
        
        system_prompt = """You are Jarvis, an intelligent AI assistant with access to a knowledge base.
When answering questions:
1. Use the provided context to give accurate, relevant answers
2. Cite sources using [1], [2], etc. when referencing specific information
3. If the context doesn't contain relevant information, say so and use your general knowledge
4. Be concise but thorough"""

        user_prompt = f"""Context from knowledge base:
{context_text}

User question: {query}

Please answer based on the context provided. Cite sources where applicable."""
    else:
        system_prompt = "You are Jarvis, a helpful AI assistant. Provide concise, accurate answers."
        user_prompt = query
    
    return system_prompt, user_prompt


def get_llm_response(
    query: str,
    context: List[Dict[str, Any]] = None,
    provider: str = None
) -> str:
    """Get response from LLM (Ollama or Groq)"""
    
    provider = provider or DEFAULT_PROVIDER
    system_prompt, user_prompt = build_prompt_with_context(query, context)
    
    if provider == "groq" and GROQ_API_KEY:
        return _get_groq_response(system_prompt, user_prompt)
    else:
        return _get_ollama_response(system_prompt, user_prompt)


def get_llm_response_stream(
    query: str,
    context: List[Dict[str, Any]] = None,
    provider: str = None
) -> Generator[str, None, None]:
    """Stream response from LLM (Ollama or Groq)"""
    
    provider = provider or DEFAULT_PROVIDER
    system_prompt, user_prompt = build_prompt_with_context(query, context)
    
    if provider == "groq" and GROQ_API_KEY:
        yield from _get_groq_response_stream(system_prompt, user_prompt)
    else:
        yield from _get_ollama_response_stream(system_prompt, user_prompt)


def _get_ollama_response(system_prompt: str, user_prompt: str) -> str:
    """Non-streaming Ollama response"""
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt}
            ]
        )
        return response.message.content
    except Exception as e:
        raise Exception(f"Ollama Error: {str(e)}")


def _get_ollama_response_stream(system_prompt: str, user_prompt: str) -> Generator[str, None, None]:
    """Streaming Ollama response with deduplication"""
    try:
        stream = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt}
            ],
            stream=True
        )
        
        accumulated_text = ""
        for chunk in stream:
            if chunk.message.content:
                content = chunk.message.content
                # Only yield new content that hasn't been seen before
                if content not in accumulated_text:
                    new_content = content[len(accumulated_text):] if accumulated_text else content
                    if new_content:
                        yield new_content
                        accumulated_text = content
    except Exception as e:
        yield f"\n\n[Error: {str(e)}]"


def _get_groq_response(system_prompt: str, user_prompt: str) -> str:
    """Non-streaming Groq response"""
    client = get_groq_client()
    if not client:
        raise Exception("Groq client not available. Check GROQ_API_KEY.")
    
    try:
        response = client.chat.completions.create(
            model="llama3-8b-8192",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=1500
        )
        return response.choices[0].message.content
    except Exception as e:
        raise Exception(f"Groq Error: {str(e)}")


def _get_groq_response_stream(system_prompt: str, user_prompt: str) -> Generator[str, None, None]:
    """Streaming Groq response"""
    client = get_groq_client()
    if not client:
        yield "[Error: Groq client not available]"
        return
    
    try:
        stream = client.chat.completions.create(
            model="llama3-8b-8192",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=1500,
            stream=True
        )
        
        seen_content = ""
        for chunk in stream:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                # Skip if we've already seen this exact content
                if content and content not in seen_content[-50:]:
                    yield content
                    seen_content += content
    except Exception as e:
        yield f"\n\n[Error: {str(e)}]"


def get_available_providers() -> List[str]:
    """Get list of available LLM providers"""
    providers = ["ollama"]  # Always available if Ollama is running
    if GROQ_API_KEY:
        providers.append("groq")
    return providers
