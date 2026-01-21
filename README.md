# Jarvis AI Assistant

<div align="center">

**Production-Grade AI Assistant with RAG, Voice, and Dual LLM Support**

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-61DAFB?style=flat&logo=react&logoColor=black)](https://reactjs.org/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind-38B2AC?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)

</div>

## 🎯 Overview

Jarvis is a production-ready AI assistant featuring:
- **Perplexity-style modern UI** with dark/light themes
- **RAG (Retrieval Augmented Generation)** with source citations
- **Dual LLM support**: Local (Phi-3 via Ollama) + Cloud (Groq)
- **Voice input/output** using Web Speech API
- **Real-time streaming** responses
- **Document upload** (PDF, DOCX, TXT) with automatic chunking

## 🚀 Features

### 💬 Chat Interface
- Clean, modern Perplexity-inspired UI
- Real-time streaming word-by-word responses
- Dark/light mode toggle
- Example prompts for quick start
- Copy to clipboard & text-to-speech

### 🧠 RAG System
- Upload documents (PDF, DOCX, TXT)
- Automatic text chunking for optimal retrieval
- Source citations with relevance scores
- Pinecone vector database integration
- Toggle RAG on/off per query

### 🎤 Voice Features
- Voice input (speech-to-text)
- Voice output (text-to-speech)
- Visual recording indicators
- Automatic transcript insertion

### ⚡ Dual LLM
- **Phi-3 Local**: Privacy-first, runs on your machine
- **Groq Cloud**: Faster responses, requires API key
- Switchable provider in UI

## 📁 Architecture

```
┌─────────────────────────────────────┐
│  Frontend (React + Tailwind)       │
│  - ChatInterface                    │
│  - VoiceButton                      │
│  - MessageBubble with SourceCards   │
└─────────────┬───────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│  Backend (FastAPI)                  │
│  - /api/chat/stream (SSE)           │
│  - /api/knowledge/upload             │
│  - RAG Service                       │
└─────┬───────────────┬───────────────┘
      │               │
      ▼               ▼
┌──────────┐    ┌──────────┐
│  Ollama  │    │ Pinecone │
│  (Phi-3) │    │ (Vectors)│
└──────────┘    └──────────┘
      │
      ▼
┌──────────┐
│   Groq   │
│  (Cloud) │
└──────────┘
```

## 🛠️ Tech Stack

**Backend:**
- FastAPI (Python)
- Ollama (Local LLM)
- Groq SDK (Cloud LLM)
- Pinecone (Vector DB)
- Sentence-Transformers (Embeddings)
- pypdf, python-docx (Document parsing)

**Frontend:**
- React 18 + Vite
- TailwindCSS v4
- Framer Motion (Animations)
- Lucide React (Icons)
- Web Speech API (Voice)

## 📋 Prerequisites

1. **Ollama** - Local LLM runtime
   ```bash
   # Install from https://ollama.ai
   ollama pull phi3:mini
   ```

2. **Pinecone Account** - Vector database
   - Sign up at https://pinecone.io
   - Get API key from dashboard

3. **Groq API Key** (Optional) - Cloud LLM
   - Get free key from https://console.groq.com

4. **Python 3.9+** and **Node.js 20+**

## 🚀 Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/Vishwa-247/Jarvis-Assistant.git
cd Jarvis-Assistant
```

### 2. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys
```

**`.env` Configuration:**
```env
PINECONE_API_KEY=your_pinecone_key_here
OLLAMA_MODEL=phi3:mini
GROQ_API_KEY=your_groq_key_here  # Optional
LLM_PROVIDER=ollama  # or "groq"
```

**Start Backend:**
```bash
uvicorn main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

**Access Application:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## 📚 API Endpoints

### Chat
- `POST /api/chat` - Non-streaming chat
- `POST /api/chat/stream` - Streaming chat with SSE
- `GET /api/providers` - List available LLM providers

### Knowledge Management
- `POST /api/knowledge` - Add text to knowledge base
- `POST /api/knowledge/document` - Add document with chunking
- `POST /api/knowledge/upload` - Upload file (PDF/DOCX/TXT)
- `GET /api/knowledge/search?q=query` - Search knowledge base
- `GET /api/knowledge/stats` - Get database stats

### System
- `GET /api/health` - Health check with RAG status

## 💡 Usage Examples

### Basic Chat
1. Open http://localhost:5173
2. Click example prompt or type your question
3. Watch the response stream in real-time

### Upload Document
1. Click upload button (↑ icon)
2. Select PDF, DOCX, or TXT file
3. Wait for processing (shows chunk count)
4. Ask questions about the document

### Voice Input
1. Click microphone button
2. Speak your question
3. Click stop when done
4. Question appears in input box

### Switch LLM Provider
1. Click provider dropdown (Phi-3/Groq)
2. Select desired provider
3. Toggle RAG on/off if needed

## 🎨 Screenshots

### Dark Mode
![Dark Mode](https://via.placeholder.com/800x450/1a1a1a/ffffff?text=Jarvis+Dark+Mode)

### Light Mode
![Light Mode](https://via.placeholder.com/800x450/f9fafb/000000?text=Jarvis+Light+Mode)

### RAG with Sources
![RAG Sources](https://via.placeholder.com/800x450/1a1a1a/ffffff?text=Source+Citations)

## 🔧 Configuration

### Custom Themes
Edit `frontend/src/index.css` to customize colors:
```css
@theme {
  --color-primary-500: #your-color;
  --color-dark-bg: #your-dark-bg;
}
```

### Model Selection
Change in `backend/.env`:
```env
OLLAMA_MODEL=phi3:mini  # or llama2, mistral, etc.
```

### RAG Settings
Edit `backend/utils/vector_db.py`:
```python
CHUNK_SIZE = 1000  # Characters per chunk
CHUNK_OVERLAP = 200  # Overlap between chunks
```

## 🐛 Troubleshooting

**Issue: Mic button not showing**
- Browser doesn't support Web Speech API
- Use HTTPS or localhost only
- Check browser compatibility: Chrome/Edge recommended

**Issue: Streaming duplicates text**
- Fixed with deduplication in `backend/utils/llm.py`
- Update to latest Ollama version

**Issue: Pinecone connection fails**
- Verify API key in `.env`
- Check index name matches in code
- Ensure index is created (auto-creates on first run)

**Issue: Frontend styling broken**
- Tailwind v4 requires `@tailwindcss/postcss`
- Run `npm install` to ensure all deps installed

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- [Ollama](https://ollama.ai) - Local LLM runtime
- [Pinecone](https://pinecone.io) - Vector database
- [Groq](https://groq.com) - Fast cloud inference
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [React](https://reactjs.org/) - UI library
- [TailwindCSS](https://tailwindcss.com/) - Utility-first CSS

## 📧 Contact

**Vishwa Teja Thouti**
- GitHub: [@Vishwa-247](https://github.com/Vishwa-247)
- Project: [Jarvis-Assistant](https://github.com/Vishwa-247/Jarvis-Assistant)

---

<div align="center">
Built with ❤️ for AI enthusiasts
</div>
