import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Eye, EyeOff, Lock, User, Zap } from 'lucide-react'
import toast from 'react-hot-toast'
import { login } from '../utils/api'
import { useAuthStore } from '../store'

export default function LoginPage() {
  const navigate = useNavigate()
  const setAuth = useAuthStore((s) => s.setAuth)

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!username || !password) {
      toast.error('Please enter credentials')
      return
    }
    setLoading(true)
    try {
      const data = await login(username, password, rememberMe)
      setAuth(data.access_token, data.username)
      toast.success(`Welcome back, ${data.username}!`)
      navigate('/chat')
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'Login failed'
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center relative overflow-hidden"
         style={{ background: 'linear-gradient(135deg, #0a0b0f 0%, #0d1020 50%, #0a0b0f 100%)' }}>
      
      {/* Background orbs */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -left-40 w-96 h-96 rounded-full opacity-10"
             style={{ background: 'radial-gradient(circle, #3366ff, transparent 70%)' }} />
        <div className="absolute -bottom-40 -right-40 w-96 h-96 rounded-full opacity-10"
             style={{ background: 'radial-gradient(circle, #00d4ff, transparent 70%)' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] opacity-5 rounded-full"
             style={{ background: 'radial-gradient(circle, #b24bff, transparent 70%)' }} />
        
        {/* Grid */}
        <div className="absolute inset-0 opacity-[0.03]"
             style={{
               backgroundImage: 'linear-gradient(#3366ff 1px, transparent 1px), linear-gradient(90deg, #3366ff 1px, transparent 1px)',
               backgroundSize: '60px 60px',
             }} />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: 'easeOut' }}
        className="relative z-10 w-full max-w-md mx-4"
      >
        {/* Card */}
        <div className="glass rounded-2xl p-8"
             style={{ border: '1px solid rgba(51,102,255,0.2)' }}>
          
          {/* Logo */}
          <div className="flex items-center justify-center mb-8">
            <div className="relative">
              <div className="w-14 h-14 rounded-2xl flex items-center justify-center glow-brand"
                   style={{ background: 'linear-gradient(135deg, #3366ff, #1a44f5)' }}>
                <Zap className="w-7 h-7 text-white" strokeWidth={2.5} />
              </div>
              <div className="absolute -inset-1 rounded-2xl opacity-30 blur-sm"
                   style={{ background: 'linear-gradient(135deg, #3366ff, #00d4ff)' }} />
            </div>
          </div>

          <div className="text-center mb-8">
            <h1 className="text-2xl font-bold mb-1">
              <span className="grad-text">TestGen AI</span>
            </h1>
            <p className="text-sm" style={{ color: '#6b7280' }}>
              API Test Case Generator · Multi-Agent RAG System
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Username */}
            <div>
              <label className="block text-xs font-medium mb-1.5" style={{ color: '#9ca3af' }}>
                USERNAME
              </label>
              <div className="relative">
                <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4"
                      style={{ color: '#4b5563' }} />
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Enter username"
                  className="w-full pl-10 pr-4 py-3 rounded-xl text-sm input-focus transition-all"
                  style={{
                    background: 'rgba(30,35,51,0.8)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    color: '#e8eaf2',
                  }}
                  autoComplete="username"
                />
              </div>
            </div>

            {/* Password */}
            <div>
              <label className="block text-xs font-medium mb-1.5" style={{ color: '#9ca3af' }}>
                PASSWORD
              </label>
              <div className="relative">
                <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4"
                      style={{ color: '#4b5563' }} />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  className="w-full pl-10 pr-11 py-3 rounded-xl text-sm input-focus transition-all"
                  style={{
                    background: 'rgba(30,35,51,0.8)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    color: '#e8eaf2',
                  }}
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 p-0.5 rounded transition-colors hover:text-white"
                  style={{ color: '#4b5563' }}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {/* Remember me */}
            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={() => setRememberMe(!rememberMe)}
                className="w-5 h-5 rounded flex items-center justify-center transition-all flex-shrink-0"
                style={{
                  background: rememberMe ? '#3366ff' : 'rgba(30,35,51,0.8)',
                  border: rememberMe ? '1px solid #3366ff' : '1px solid rgba(255,255,255,0.12)',
                }}
              >
                {rememberMe && (
                  <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 12 12">
                    <path d="M2 6l3 3 5-5" stroke="currentColor" strokeWidth="1.5"
                          strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                )}
              </button>
              <span className="text-sm" style={{ color: '#9ca3af' }}>Remember me (7 days)</span>
            </div>

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3.5 rounded-xl font-semibold text-sm transition-all relative overflow-hidden mt-2"
              style={{
                background: loading
                  ? 'rgba(51,102,255,0.5)'
                  : 'linear-gradient(135deg, #3366ff, #1a44f5)',
                color: 'white',
                boxShadow: loading ? 'none' : '0 4px 24px rgba(51,102,255,0.35)',
              }}
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <svg className="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10"
                            stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor"
                          d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  Signing in...
                </span>
              ) : 'Sign In'}
            </button>
          </form>

          {/* Demo credentials */}
          <div className="mt-6 p-3.5 rounded-xl"
               style={{ background: 'rgba(51,102,255,0.08)', border: '1px solid rgba(51,102,255,0.15)' }}>
            <p className="text-xs font-medium mb-2" style={{ color: '#3366ff' }}>
              Demo Credentials
            </p>
            <div className="grid grid-cols-3 gap-2">
              {[
                { user: 'admin', pass: 'admin123' },
                { user: 'tester', pass: 'test123' },
                { user: 'demo', pass: 'demo123' },
              ].map(({ user, pass }) => (
                <button
                  key={user}
                  onClick={() => { setUsername(user); setPassword(pass) }}
                  className="text-left p-2 rounded-lg transition-colors hover:bg-white/5"
                  style={{ border: '1px solid rgba(255,255,255,0.06)' }}
                >
                  <div className="text-xs font-mono" style={{ color: '#e8eaf2' }}>{user}</div>
                  <div className="text-xs font-mono" style={{ color: '#6b7280' }}>{pass}</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        <p className="text-center text-xs mt-4" style={{ color: '#374151' }}>
          Session expires after 20 minutes of inactivity
        </p>
      </motion.div>
    </div>
  )
}
