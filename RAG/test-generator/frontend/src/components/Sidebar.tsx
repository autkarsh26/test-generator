import React from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { 
  Zap, Plus, Database, LogOut, User, Clock,
  ChevronRight, Sparkles 
} from 'lucide-react'
import toast from 'react-hot-toast'
import { logout } from '../utils/api'
import { useAuthStore, useChatStore } from '../store'

const EXAMPLE_PROMPTS = [
  "Generate positive test cases for the user login API",
  "Create negative test cases for POST /users endpoint",
  "Generate all test types for the product creation API",
  "Create security test cases for the authentication endpoints",
  "Generate edge case tests for the order update API",
  "Create contract tests for the GET /products endpoint",
]

interface SidebarProps {
  onIngest: () => void
  onNewChat: () => void
}

export default function Sidebar({ onIngest, onNewChat }: SidebarProps) {
  const navigate = useNavigate()
  const { username, clearAuth } = useAuthStore()
  const { ingestedSources, messages } = useChatStore()

  const handleLogout = async () => {
    try {
      await logout()
    } catch {}
    clearAuth()
    toast.success('Logged out')
    navigate('/login')
  }

  return (
    <motion.aside
      initial={{ x: -20, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      className="flex flex-col h-full"
      style={{
        width: '260px',
        background: '#0a0c14',
        borderRight: '1px solid rgba(255,255,255,0.05)',
      }}
    >
      {/* Logo */}
      <div className="p-5 pb-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center"
               style={{ background: 'linear-gradient(135deg, #3366ff, #1a44f5)' }}>
            <Zap className="w-4.5 h-4.5 text-white" strokeWidth={2.5} />
          </div>
          <div>
            <div className="font-bold text-sm" style={{ color: '#e8eaf2' }}>
              TestGen<span className="grad-text"> AI</span>
            </div>
            <div className="text-xs" style={{ color: '#374151' }}>
              Multi-Agent RAG
            </div>
          </div>
        </div>
      </div>

      {/* Actions */}
      <div className="px-3 space-y-1.5">
        <button
          onClick={onNewChat}
          className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm font-medium transition-all hover:bg-white/[0.05]"
          style={{
            background: 'rgba(51,102,255,0.1)',
            color: '#598dff',
            border: '1px solid rgba(51,102,255,0.2)',
          }}
        >
          <Plus className="w-4 h-4" />
          New Chat
        </button>

        <button
          onClick={onIngest}
          className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm font-medium transition-all hover:bg-white/[0.05]"
          style={{
            background: 'rgba(255,255,255,0.03)',
            color: '#9ca3af',
            border: '1px solid rgba(255,255,255,0.06)',
          }}
        >
          <Database className="w-4 h-4" />
          Ingest API Spec
          {ingestedSources.length > 0 && (
            <span className="ml-auto text-xs px-1.5 py-0.5 rounded-full"
                  style={{ background: 'rgba(0,232,122,0.15)', color: '#00e87a' }}>
              {ingestedSources.length}
            </span>
          )}
        </button>
      </div>

      {/* Sources */}
      {ingestedSources.length > 0 && (
        <div className="px-3 mt-4">
          <p className="text-xs font-medium px-1 mb-2" style={{ color: '#374151' }}>
            INDEXED SOURCES
          </p>
          <div className="space-y-1">
            {ingestedSources.slice(0, 5).map((src) => (
              <div key={src}
                   className="flex items-center gap-2 px-3 py-2 rounded-lg"
                   style={{ background: 'rgba(0,232,122,0.04)', border: '1px solid rgba(0,232,122,0.1)' }}>
                <div className="w-1.5 h-1.5 rounded-full" style={{ background: '#00e87a' }} />
                <span className="text-xs font-mono truncate" style={{ color: '#6b7280' }}>
                  {src}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Example prompts */}
      <div className="px-3 mt-5 flex-1 overflow-y-auto">
        <div className="flex items-center gap-1.5 px-1 mb-2">
          <Sparkles className="w-3 h-3" style={{ color: '#374151' }} />
          <p className="text-xs font-medium" style={{ color: '#374151' }}>
            EXAMPLE PROMPTS
          </p>
        </div>
        <div className="space-y-1">
          {EXAMPLE_PROMPTS.map((prompt, i) => (
            <button
              key={i}
              onClick={() => {
                // Dispatch to chat input via custom event
                window.dispatchEvent(new CustomEvent('set-prompt', { detail: prompt }))
              }}
              className="w-full text-left px-3 py-2 rounded-lg text-xs transition-colors hover:bg-white/[0.04] flex items-center gap-2 group"
              style={{ color: '#4b5563' }}
            >
              <ChevronRight className="w-3 h-3 flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity"
                            style={{ color: '#3366ff' }} />
              <span className="group-hover:text-gray-400 transition-colors line-clamp-2">
                {prompt}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Footer */}
      <div className="p-3 mt-auto"
           style={{ borderTop: '1px solid rgba(255,255,255,0.05)' }}>
        {/* Session timer */}
        <div className="flex items-center gap-2 px-3 py-2 rounded-xl mb-2"
             style={{ background: 'rgba(255,179,71,0.07)', border: '1px solid rgba(255,179,71,0.12)' }}>
          <Clock className="w-3.5 h-3.5 flex-shrink-0" style={{ color: '#ffb347' }} />
          <span className="text-xs" style={{ color: '#ffb347' }}>
            Session · 20 min max
          </span>
        </div>

        {/* User */}
        <div className="flex items-center gap-2.5 px-3 py-2 rounded-xl group cursor-default"
             style={{ background: 'rgba(255,255,255,0.03)' }}>
          <div className="w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold"
               style={{ background: 'rgba(51,102,255,0.15)', color: '#3366ff' }}>
            {username?.[0]?.toUpperCase() || 'U'}
          </div>
          <span className="text-sm flex-1 truncate" style={{ color: '#9ca3af' }}>
            {username}
          </span>
          <button
            onClick={handleLogout}
            className="p-1 rounded-lg hover:bg-red-500/10 transition-colors opacity-0 group-hover:opacity-100"
            title="Logout"
          >
            <LogOut className="w-3.5 h-3.5" style={{ color: '#ff4d6d' }} />
          </button>
        </div>
      </div>
    </motion.aside>
  )
}
