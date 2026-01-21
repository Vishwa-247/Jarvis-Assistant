import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Send, Sparkles, Sun, Moon, Upload, Database, 
  Settings, ChevronDown, Zap, Brain, X
} from 'lucide-react';
import MessageBubble from './MessageBubble';
import VoiceButton, { speakText } from '../Voice/VoiceButton';
import { streamMessage, uploadDocument, getHealth } from '../../services/api';

const EXAMPLE_PROMPTS = [
  "What information do you have in your knowledge base?",
  "Explain how RAG (Retrieval Augmented Generation) works",
  "What are the benefits of self-hosted AI?",
  "Summarize the key points from uploaded documents"
];

export default function ChatInterface() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isDark, setIsDark] = useState(true);
  const [useRAG, setUseRAG] = useState(true);
  const [provider, setProvider] = useState('ollama');
  const [showSettings, setShowSettings] = useState(false);
  const [status, setStatus] = useState(null);
  const [uploadStatus, setUploadStatus] = useState(null);
  
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  // Initialize
  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDark);
    
    // Check backend health
    getHealth().then(setStatus).catch(() => setStatus(null));
  }, [isDark]);

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    // Add placeholder for assistant response
    const assistantMessage = { role: 'assistant', content: '', sources: [] };
    setMessages(prev => [...prev, assistantMessage]);

    try {
      for await (const chunk of streamMessage(input, { useRAG, provider })) {
        if (chunk.type === 'sources') {
          setMessages(prev => {
            const updated = [...prev];
            updated[updated.length - 1].sources = chunk.data;
            return updated;
          });
        } else if (chunk.type === 'text') {
          setMessages(prev => {
            const updated = [...prev];
            updated[updated.length - 1].content += chunk.data;
            return updated;
          });
        } else if (chunk.type === 'error') {
          setMessages(prev => {
            const updated = [...prev];
            updated[updated.length - 1].content = `Error: ${chunk.data}`;
            return updated;
          });
        }
      }
    } catch (error) {
      setMessages(prev => {
        const updated = [...prev];
        updated[updated.length - 1].content = `Error: ${error.message}. Make sure the backend is running.`;
        return updated;
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploadStatus({ type: 'loading', message: `Uploading ${file.name}...` });

    try {
      const result = await uploadDocument(file);
      setUploadStatus({ 
        type: 'success', 
        message: `Uploaded "${file.name}" (${result.chunks} chunks)` 
      });
      setTimeout(() => setUploadStatus(null), 3000);
    } catch (error) {
      setUploadStatus({ type: 'error', message: error.message });
      setTimeout(() => setUploadStatus(null), 5000);
    }

    event.target.value = '';
  };

  const handleVoiceTranscript = (transcript) => {
    setInput(transcript);
  };

  return (
    <div className={`min-h-screen ${isDark ? 'dark bg-dark-bg' : 'bg-gray-50'}`}>
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 bg-white/80 dark:bg-dark-bg/80 backdrop-blur-lg border-b border-gray-200 dark:border-dark-border">
        <div className="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="font-semibold text-gray-900 dark:text-white">Jarvis</span>
            {status && (
              <span className="text-xs px-2 py-0.5 rounded-full bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400">
                {status.rag?.status === 'connected' ? 'RAG Active' : 'Online'}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {/* Provider Toggle */}
            <div className="relative">
              <button
                onClick={() => setShowSettings(!showSettings)}
                className="flex items-center gap-2 px-3 py-1.5 text-sm rounded-lg bg-gray-100 dark:bg-dark-card text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-dark-border transition-colors"
              >
                {provider === 'groq' ? <Zap className="w-4 h-4" /> : <Brain className="w-4 h-4" />}
                <span className="hidden sm:inline">{provider === 'groq' ? 'Groq' : 'Phi-3'}</span>
                <ChevronDown className="w-3 h-3" />
              </button>

              <AnimatePresence>
                {showSettings && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 10 }}
                    className="absolute right-0 mt-2 w-48 bg-white dark:bg-dark-card rounded-lg shadow-lg border border-gray-200 dark:border-dark-border p-2"
                  >
                    <button
                      onClick={() => { setProvider('ollama'); setShowSettings(false); }}
                      className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
                        provider === 'ollama' 
                          ? 'bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-400' 
                          : 'hover:bg-gray-100 dark:hover:bg-dark-border text-gray-700 dark:text-gray-300'
                      }`}
                    >
                      <Brain className="w-4 h-4" />
                      Phi-3 (Local)
                    </button>
                    <button
                      onClick={() => { setProvider('groq'); setShowSettings(false); }}
                      className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
                        provider === 'groq' 
                          ? 'bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-400' 
                          : 'hover:bg-gray-100 dark:hover:bg-dark-border text-gray-700 dark:text-gray-300'
                      }`}
                    >
                      <Zap className="w-4 h-4" />
                      Groq (Cloud)
                    </button>
                    <hr className="my-2 border-gray-200 dark:border-dark-border" />
                    <label className="flex items-center gap-2 px-3 py-2 text-sm text-gray-700 dark:text-gray-300 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={useRAG}
                        onChange={(e) => setUseRAG(e.target.checked)}
                        className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                      />
                      Use Knowledge Base
                    </label>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Upload Button */}
            <button
              onClick={() => fileInputRef.current?.click()}
              className="p-2 rounded-lg bg-gray-100 dark:bg-dark-card text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-dark-border transition-colors"
              title="Upload document to knowledge base"
            >
              <Upload className="w-4 h-4" />
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.txt,.docx"
              onChange={handleFileUpload}
              className="hidden"
            />

            {/* Theme Toggle */}
            <button
              onClick={() => setIsDark(!isDark)}
              className="p-2 rounded-lg bg-gray-100 dark:bg-dark-card text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-dark-border transition-colors"
            >
              {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
          </div>
        </div>
      </header>

      {/* Upload Status */}
      <AnimatePresence>
        {uploadStatus && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className={`fixed top-16 left-1/2 -translate-x-1/2 z-50 px-4 py-2 rounded-lg shadow-lg ${
              uploadStatus.type === 'success' ? 'bg-green-500' :
              uploadStatus.type === 'error' ? 'bg-red-500' : 'bg-primary-500'
            } text-white text-sm`}
          >
            {uploadStatus.message}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <main className="pt-14 pb-32 min-h-screen">
        <div className="max-w-3xl mx-auto px-4">
          {/* Welcome Screen */}
          {messages.length === 0 && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="pt-20 text-center"
            >
              <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center mb-6">
                <Sparkles className="w-8 h-8 text-white" />
              </div>
              <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
                Hello, I'm Jarvis
              </h1>
              <p className="text-gray-600 dark:text-gray-400 mb-8">
                Your AI assistant with knowledge retrieval. Ask me anything!
              </p>

              {/* Example Prompts */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-xl mx-auto">
                {EXAMPLE_PROMPTS.map((prompt, idx) => (
                  <button
                    key={idx}
                    onClick={() => setInput(prompt)}
                    className="text-left p-4 rounded-xl bg-white dark:bg-dark-card border border-gray-200 dark:border-dark-border hover:border-primary-300 dark:hover:border-primary-700 transition-colors group"
                  >
                    <p className="text-sm text-gray-700 dark:text-gray-300 group-hover:text-primary-600 dark:group-hover:text-primary-400">
                      {prompt}
                    </p>
                  </button>
                ))}
              </div>

              {/* RAG Info */}
              {status?.rag?.total_vectors > 0 && (
                <div className="mt-8 inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-400 text-sm">
                  <Database className="w-4 h-4" />
                  {status.rag.total_vectors} documents in knowledge base
                </div>
              )}
            </motion.div>
          )}

          {/* Messages */}
          <div className="space-y-6 py-6">
            {messages.map((message, idx) => (
              <MessageBubble 
                key={idx} 
                message={message}
                isStreaming={isLoading && idx === messages.length - 1 && message.role === 'assistant'}
                onSpeak={speakText}
              />
            ))}

            {/* Loading indicator */}
            {isLoading && messages[messages.length - 1]?.content === '' && (
              <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400">
                <div className="flex gap-1">
                  <span className="w-2 h-2 bg-primary-500 rounded-full loading-dot"></span>
                  <span className="w-2 h-2 bg-primary-500 rounded-full loading-dot"></span>
                  <span className="w-2 h-2 bg-primary-500 rounded-full loading-dot"></span>
                </div>
                <span className="text-sm">Thinking...</span>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>
      </main>

      {/* Input Area */}
      <div className="fixed bottom-0 left-0 right-0 bg-gradient-to-t from-white via-white dark:from-dark-bg dark:via-dark-bg to-transparent pt-6 pb-4">
        <div className="max-w-3xl mx-auto px-4">
          <div className="flex items-end gap-3 bg-white dark:bg-dark-card rounded-2xl border border-gray-200 dark:border-dark-border shadow-lg p-2">
            <VoiceButton onTranscript={handleVoiceTranscript} disabled={isLoading} />
            
            <div className="flex-1">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                placeholder="Ask anything..."
                rows={1}
                className="w-full resize-none bg-transparent border-0 focus:ring-0 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 py-2 px-2"
                style={{ maxHeight: '150px' }}
                disabled={isLoading}
              />
            </div>

            <button
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              className="p-3 rounded-xl bg-primary-600 text-white hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send className="w-5 h-5" />
            </button>
          </div>

          <p className="text-center text-xs text-gray-500 dark:text-gray-500 mt-2">
            {useRAG ? '🔍 RAG enabled' : '💭 Direct chat'} • {provider === 'groq' ? '⚡ Groq' : '🧠 Phi-3 Local'}
          </p>
        </div>
      </div>
    </div>
  );
}
