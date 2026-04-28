import React, { useState, useRef, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  Send, Zap, ChevronDown, Sparkles, 
  TestTube, Cpu, ArrowDown
} from 'lucide-react'
import toast from 'react-hot-toast'
import { v4 as uuidv4 } from 'uuid'
import { createSession, sendMessage } from '../utils/api'
import { useAuthStore, useChatStore, type Message } from '../store'
import MessageBubble from '../components/MessageBubble'
import Sidebar from '../components/Sidebar'
import IngestModal from '../components/IngestModal'

const WELCOME_SUGGESTIONS = [
  { label: "Login API tests", prompt: "Generate positive and negative test cases for the user login API" },
  { label: "Create endpoint", prompt: "Generate all test types for the POST /users endpoint" },
  { label: "Security tests", prompt: "Create security test cases for the authentication endpoints" },
  { label: "Edge cases", prompt: "Generate edge case tests for the GET /products/{id} endpoint" },
]

function WelcomeScreen({ onSuggest }: { onSuggest: (p: string) => void }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex flex-col items-center justify-center h-full text-center px-6 py-12"
    >
      {/* Icon */}
      <div className="relative mb-6">
        <div className="w-20 h-20 rounded-3xl flex items-center justify-center"
             style={{ background: 'linear-gradient(135deg, #1a44f5, #3366ff)' }}>
          <Zap className="w-10 h-10 text-white" strokeWidth={2} />
        </div>
        <div className="absolute -inset-2 rounded-3xl opacity-20 blur-xl"
             style={{ background: 'linear-gradient(135deg, #3366ff, #00d4ff)' }} />
        <div className="absolute -top-1 -right-1 w-6 h-6 rounded-full flex items-center justify-center"
             style={{ background: '#00e87a' }}>
          <TestTube className="w-3.5 h-3.5 text-black" />
        </div>
      </div>

      <h1 className="text-2xl font-bold mb-2">
        <span className="grad-text">TestGen AI</span>
      </h1>
      <p className="text-sm mb-1" style={{ color: '#6b7280' }}>
        Multi-Agent API Test Case Generator
      </p>
      <p className="text-xs mb-8" style={{ color: '#374151' }}>
        RAG-powered · Self-correcting · Anti-hallucination
      </p>

      {/* Feature pills */}
      <div className="flex flex-wrap gap-2 justify-center mb-8">
        {[
          { icon: <Cpu className="w-3 h-3" />, label: '8 Specialized Agents' },
          { icon: <Sparkles className="w-3 h-3" />, label: 'Swagger RAG' },
          { icon: <TestTube className="w-3 h-3" />, label: 'Structured Test Cases' },
        ].map(({ icon, label }) => (
          <span key={label}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium"
                style={{
                  background: 'rgba(51,102,255,0.1)',
                  color: '#598dff',
                  border: '1px solid rgba(51,102,255,0.2)',
                }}>
            {icon}
            {label}
          </span>
        ))}
      </div>

      {/* Suggestions */}
      <div className="grid grid-cols-2 gap-2 w-full max-w-md">
        {WELCOME_SUGGESTIONS.map(({ label, prompt }) => (
          <button
            key={label}
            onClick={() => onSuggest(prompt)}
            className="text-left p-3.5 rounded-xl transition-all hover:bg-white/[0.04] hover:border-brand-500/40 group"
            style={{
              background: 'rgba(255,255,255,0.03)',
              border: '1px solid rgba(255,255,255,0.06)',
            }}
          >
            <div className="text-sm font-medium mb-1 group-hover:text-white transition-colors"
                 style={{ color: '#d1d5db' }}>
              {label}
            </div>
            <div className="text-xs line-clamp-2" style={{ color: '#4b5563' }}>
              {prompt}
            </div>
          </button>
        ))}
      </div>

      <p className="mt-8 text-xs" style={{ color: '#1f2937' }}>
        Upload a Swagger spec via the sidebar to get started
      </p>
    </motion.div>
  )
}

export default function ChatPage() {
  const navigate = useNavigate()
  const { isAuthenticated } = useAuthStore()
  const { sessionId, messages, isTyping, setSession, addMessage, updateLastMessage, setTyping, clearMessages } = useChatStore()

  const [input, setInput] = useState('')
  const [showIngest, setShowIngest] = useState(false)
  const [showScrollBtn, setShowScrollBtn] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  // Auth guard
  useEffect(() => {
    if (!isAuthenticated) navigate('/login')
  }, [isAuthenticated])

  // Example prompt listener (from sidebar)
  useEffect(() => {
    const handler = (e: any) => {
      setInput(e.detail)
      inputRef.current?.focus()
    }
    window.addEventListener('set-prompt', handler)
    return () => window.removeEventListener('set-prompt', handler)
  }, [])

  // Auto-scroll
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  useEffect(() => {
    if (!showScrollBtn) scrollToBottom()
  }, [messages, isTyping])

  const handleScroll = () => {
    const el = scrollRef.current
    if (!el) return
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 150
    setShowScrollBtn(!nearBottom)
  }

  // Ensure session exists
  const ensureSession = async (): Promise<string> => {
    if (sessionId) return sessionId
    const data = await createSession()
    setSession(data.session_id)
    return data.session_id
  }

  const handleNewChat = () => {
    clearMessages()
    setSession('')
    setInput('')
  }

  const handleSend = async (promptOverride?: string) => {
    const text = (promptOverride || input).trim()
    if (!text || isTyping) return
    setInput('')

    // Add user message
    const userMsg: Message = {
      id: uuidv4(),
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    }
    addMessage(userMsg)

    // Add loading indicator
    const loadingId = uuidv4()
    addMessage({
      id: loadingId,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      isLoading: true,
    })
    setTyping(true)

    try {
      const sid = await ensureSession()
      const res = await sendMessage(sid, text)

      updateLastMessage({
        id: loadingId,
        content: res.message,
        agent_trace: res.agent_trace,
        sources: res.sources,
        test_cases: res.test_cases,
        clarification_needed: res.clarification_needed,
        isLoading: false,
      })
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'Something went wrong. Please try again.'
      updateLastMessage({
        id: loadingId,
        content: msg,
        isLoading: false,
      })
      if (err?.response?.status === 404) {
        toast.error('Session expired. Starting a new one.')
        setSession('')
      }
    } finally {
      setTyping(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  // Auto-resize textarea
  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value)
    e.target.style.height = 'auto'
    e.target.style.height = Math.min(e.target.scrollHeight, 160) + 'px'
  }

  return (
    <div className="flex h-screen overflow-hidden" style={{ background: '#0a0b0f' }}>
      <Sidebar onIngest={() => setShowIngest(true)} onNewChat={handleNewChat} />

      {/* Main chat area */}
      <div className="flex flex-col flex-1 min-w-0">
        {/* Header */}
        <div
          className="flex items-center justify-between px-6 py-3.5 flex-shrink-0"
          style={{
            borderBottom: '1px solid rgba(255,255,255,0.05)',
            background: 'rgba(10,11,15,0.8)',
            backdropFilter: 'blur(12px)',
          }}
        >
          <div className="flex items-center gap-3">
            <TestTube className="w-4 h-4" style={{ color: '#3366ff' }} />
            <span className="text-sm font-semibold" style={{ color: '#e8eaf2' }}>
              API Test Generator
            </span>
            {messages.length > 0 && (
              <span className="text-xs px-2 py-0.5 rounded-full"
                    style={{ background: 'rgba(51,102,255,0.1)', color: '#598dff' }}>
                {messages.filter((m) => m.role === 'user').length} queries
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1.5 text-xs"
                 style={{ color: isTyping ? '#ffb347' : '#374151' }}>
              <div
                className="w-1.5 h-1.5 rounded-full"
                style={{
                  background: isTyping ? '#ffb347' : '#1f2937',
                  boxShadow: isTyping ? '0 0 6px #ffb347' : 'none',
                  animation: isTyping ? 'pulse 1s ease infinite' : 'none',
                }}
              />
              {isTyping ? 'Processing...' : 'Ready'}
            </div>
          </div>
        </div>

        {/* Messages */}
        <div
          ref={scrollRef}
          onScroll={handleScroll}
          className="flex-1 overflow-y-auto"
          style={{ padding: '24px 0' }}
        >
          <div className="max-w-3xl mx-auto px-4 space-y-6">
            {messages.length === 0 ? (
              <WelcomeScreen onSuggest={(p) => handleSend(p)} />
            ) : (
              messages.map((msg) => (
                <MessageBubble key={msg.id} message={msg} />
              ))
            )}
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Scroll to bottom */}
        <AnimatePresence>
          {showScrollBtn && (
            <motion.button
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.8 }}
              onClick={scrollToBottom}
              className="absolute bottom-24 right-8 p-2.5 rounded-full shadow-lg"
              style={{
                background: '#1e2333',
                border: '1px solid rgba(255,255,255,0.1)',
              }}
            >
              <ArrowDown className="w-4 h-4 text-gray-400" />
            </motion.button>
          )}
        </AnimatePresence>

        {/* Input area */}
        <div
          className="flex-shrink-0 px-4 py-4"
          style={{ borderTop: '1px solid rgba(255,255,255,0.05)' }}
        >
          <div className="max-w-3xl mx-auto">
            <div
              className="flex items-end gap-3 p-3 rounded-2xl transition-all"
              style={{
                background: '#13161e',
                border: `1px solid ${input ? 'rgba(51,102,255,0.3)' : 'rgba(255,255,255,0.07)'}`,
                boxShadow: input ? '0 0 0 2px rgba(51,102,255,0.1)' : 'none',
              }}
            >
              <textarea
                ref={inputRef}
                value={input}
                onChange={handleInputChange}
                onKeyDown={handleKeyDown}
                placeholder="Ask me to generate test cases... (e.g., 'Generate negative tests for POST /users')"
                rows={1}
                className="flex-1 bg-transparent resize-none text-sm outline-none leading-relaxed"
                style={{
                  color: '#e8eaf2',
                  minHeight: '24px',
                  maxHeight: '160px',
                  fontFamily: 'Sora, sans-serif',
                }}
              />
              <button
                onClick={() => handleSend()}
                disabled={!input.trim() || isTyping}
                className="flex-shrink-0 w-9 h-9 rounded-xl flex items-center justify-center transition-all"
                style={{
                  background: input.trim() && !isTyping
                    ? 'linear-gradient(135deg, #3366ff, #1a44f5)'
                    : 'rgba(255,255,255,0.05)',
                  boxShadow: input.trim() && !isTyping ? '0 4px 16px rgba(51,102,255,0.3)' : 'none',
                }}
              >
                <Send
                  className="w-4 h-4"
                  style={{ color: input.trim() && !isTyping ? 'white' : '#374151' }}
                />
              </button>
            </div>
            <p className="text-center text-xs mt-2" style={{ color: '#1f2937' }}>
              Enter to send · Shift+Enter for new line · Session resets after 20 min
            </p>
          </div>
        </div>
      </div>

      {/* Ingest modal */}
      {showIngest && <IngestModal onClose={() => setShowIngest(false)} />}
    </div>
  )
}
