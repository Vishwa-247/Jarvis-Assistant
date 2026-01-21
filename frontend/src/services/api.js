const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Non-streaming chat
export async function sendMessage(message, options = {}) {
  const { useRAG = true, provider = null } = options;
  
  const response = await fetch(`${API_URL}/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      message,
      use_rag: useRAG,
      provider,
    }),
  });

  if (!response.ok) {
    throw new Error('Failed to get response');
  }

  return response.json();
}

// Streaming chat with SSE
export async function* streamMessage(message, options = {}) {
  const { useRAG = true, provider = null } = options;
  
  const response = await fetch(`${API_URL}/api/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      message,
      use_rag: useRAG,
      provider,
    }),
  });

  if (!response.ok) {
    throw new Error('Failed to get response');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    // Append new data to buffer
    buffer += decoder.decode(value, { stream: true });
    
    // Process complete lines
    const lines = buffer.split('\n');
    
    // Keep the last incomplete line in buffer
    buffer = lines.pop() || '';

    for (const line of lines) {
      const trimmedLine = line.trim();
      if (!trimmedLine) continue;
      
      if (trimmedLine.startsWith('data: ')) {
        const data = trimmedLine.slice(6);
        if (!data) continue;
        
        try {
          const parsed = JSON.parse(data);
          yield parsed;
        } catch (e) {
          // Ignore parse errors for incomplete JSON
        }
      }
    }
  }

  // Process any remaining data in buffer
  if (buffer.trim()) {
    const trimmedLine = buffer.trim();
    if (trimmedLine.startsWith('data: ')) {
      const data = trimmedLine.slice(6);
      if (data) {
        try {
          const parsed = JSON.parse(data);
          yield parsed;
        } catch (e) {
          // Ignore
        }
      }
    }
  }
}

// Upload document
export async function uploadDocument(file, metadata = {}) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('metadata', JSON.stringify(metadata));

  const response = await fetch(`${API_URL}/api/knowledge/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error('Failed to upload document');
  }

  return response.json();
}

// Add text knowledge
export async function addKnowledge(text, metadata = {}) {
  const response = await fetch(`${API_URL}/api/knowledge`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ text, metadata }),
  });

  if (!response.ok) {
    throw new Error('Failed to add knowledge');
  }

  return response.json();
}

// Search knowledge
export async function searchKnowledge(query, topK = 5) {
  const response = await fetch(
    `${API_URL}/api/knowledge/search?q=${encodeURIComponent(query)}&top_k=${topK}`
  );

  if (!response.ok) {
    throw new Error('Failed to search knowledge');
  }

  return response.json();
}

// Get health/status
export async function getHealth() {
  const response = await fetch(`${API_URL}/api/health`);
  return response.json();
}

// Get available providers
export async function getProviders() {
  const response = await fetch(`${API_URL}/api/providers`);
  return response.json();
}
