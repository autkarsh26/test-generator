import React, { useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { X, Upload, Link, CheckCircle, Trash2, Database, FileJson } from 'lucide-react'
import toast from 'react-hot-toast'
import { ingestSwaggerFile, ingestSwaggerUrl, listSources, deleteSource } from '../utils/api'
import { useChatStore } from '../store'

interface IngestModalProps {
  onClose: () => void
}

export default function IngestModal({ onClose }: IngestModalProps) {
  const [tab, setTab] = useState<'file' | 'url' | 'sources'>('file')
  const [sourceName, setSourceName] = useState('')
  const [url, setUrl] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [sources, setSources] = useState<string[]>([])
  const fileRef = useRef<HTMLInputElement>(null)
  const setIngestedSources = useChatStore((s) => s.setIngestedSources)

  React.useEffect(() => {
    if (tab === 'sources') loadSources()
  }, [tab])

  const loadSources = async () => {
    try {
      const data = await listSources()
      setSources(data.sources || [])
      setIngestedSources(data.sources || [])
    } catch {}
  }

  const handleFileIngest = async () => {
    if (!file) { toast.error('Select a file first'); return }
    const name = sourceName || file.name.replace(/\.(json|yaml|yml)$/, '')
    setLoading(true)
    try {
      const res = await ingestSwaggerFile(file, name)
      toast.success(res.message || `Ingested ${res.chunks_added} endpoints`)
      setFile(null)
      setSourceName('')
      setTab('sources')
    } catch (e: any) {
      toast.error(e?.response?.data?.detail || 'Ingestion failed')
    } finally {
      setLoading(false)
    }
  }

  const handleUrlIngest = async () => {
    if (!url) { toast.error('Enter a URL first'); return }
    const name = sourceName || new URL(url).hostname
    setLoading(true)
    try {
      const res = await ingestSwaggerUrl(url, name)
      toast.success(res.message || `Ingested ${res.chunks_added} endpoints`)
      setUrl('')
      setSourceName('')
      setTab('sources')
    } catch (e: any) {
      toast.error(e?.response?.data?.detail || 'Ingestion failed')
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (name: string) => {
    try {
      await deleteSource(name)
      toast.success(`Removed '${name}'`)
      loadSources()
    } catch {
      toast.error('Delete failed')
    }
  }

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 flex items-center justify-center p-4"
        style={{ background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(4px)' }}
        onClick={onClose}
      >
        <motion.div
          initial={{ scale: 0.95, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.95, opacity: 0 }}
          className="w-full max-w-lg rounded-2xl p-6"
          style={{
            background: '#0f1117',
            border: '1px solid rgba(51,102,255,0.25)',
            boxShadow: '0 24px 80px rgba(0,0,0,0.5)',
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header */}
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg flex items-center justify-center"
                   style={{ background: 'rgba(51,102,255,0.15)' }}>
                <Database className="w-4 h-4" style={{ color: '#3366ff' }} />
              </div>
              <div>
                <h2 className="font-semibold text-sm" style={{ color: '#e8eaf2' }}>
                  Ingest API Knowledge
                </h2>
                <p className="text-xs" style={{ color: '#6b7280' }}>
                  Swagger / OpenAPI 2.x & 3.x
                </p>
              </div>
            </div>
            <button onClick={onClose}
                    className="p-1.5 rounded-lg hover:bg-white/10 transition-colors">
              <X className="w-4 h-4 text-gray-500" />
            </button>
          </div>

          {/* Tabs */}
          <div className="flex gap-1 mb-5 p-1 rounded-xl"
               style={{ background: 'rgba(255,255,255,0.04)' }}>
            {[
              { key: 'file', label: 'Upload File', icon: <Upload className="w-3.5 h-3.5" /> },
              { key: 'url', label: 'From URL', icon: <Link className="w-3.5 h-3.5" /> },
              { key: 'sources', label: 'Sources', icon: <Database className="w-3.5 h-3.5" /> },
            ].map(({ key, label, icon }) => (
              <button
                key={key}
                onClick={() => setTab(key as any)}
                className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-xs font-medium transition-all"
                style={{
                  background: tab === key ? 'rgba(51,102,255,0.2)' : 'transparent',
                  color: tab === key ? '#598dff' : '#6b7280',
                }}
              >
                {icon}
                {label}
              </button>
            ))}
          </div>

          {/* Source Name (shared) */}
          {tab !== 'sources' && (
            <div className="mb-4">
              <label className="text-xs font-medium mb-1.5 block" style={{ color: '#9ca3af' }}>
                SOURCE NAME (optional)
              </label>
              <input
                value={sourceName}
                onChange={(e) => setSourceName(e.target.value)}
                placeholder="e.g. my-api-v2"
                className="w-full px-3 py-2.5 rounded-xl text-sm input-focus"
                style={{
                  background: 'rgba(30,35,51,0.8)',
                  border: '1px solid rgba(255,255,255,0.08)',
                  color: '#e8eaf2',
                }}
              />
            </div>
          )}

          {/* File tab */}
          {tab === 'file' && (
            <div className="space-y-4">
              <div
                className="border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors"
                style={{
                  borderColor: file ? '#3366ff' : 'rgba(255,255,255,0.1)',
                  background: file ? 'rgba(51,102,255,0.05)' : 'transparent',
                }}
                onClick={() => fileRef.current?.click()}
              >
                <input
                  ref={fileRef}
                  type="file"
                  accept=".json,.yaml,.yml"
                  className="hidden"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />
                {file ? (
                  <div className="flex items-center justify-center gap-2">
                    <FileJson className="w-5 h-5" style={{ color: '#3366ff' }} />
                    <span className="text-sm font-medium" style={{ color: '#e8eaf2' }}>
                      {file.name}
                    </span>
                    <span className="text-xs" style={{ color: '#6b7280' }}>
                      ({(file.size / 1024).toFixed(1)} KB)
                    </span>
                  </div>
                ) : (
                  <>
                    <Upload className="w-8 h-8 mx-auto mb-2" style={{ color: '#374151' }} />
                    <p className="text-sm" style={{ color: '#6b7280' }}>
                      Drop or click to upload Swagger/OpenAPI spec
                    </p>
                    <p className="text-xs mt-1" style={{ color: '#374151' }}>
                      .json, .yaml, .yml — OpenAPI 2.x & 3.x
                    </p>
                  </>
                )}
              </div>
              <button
                onClick={handleFileIngest}
                disabled={!file || loading}
                className="w-full py-3 rounded-xl text-sm font-semibold transition-all"
                style={{
                  background: file && !loading ? 'linear-gradient(135deg, #3366ff, #1a44f5)' : 'rgba(51,102,255,0.3)',
                  color: 'white',
                }}
              >
                {loading ? 'Processing...' : 'Ingest & Index Endpoints'}
              </button>
            </div>
          )}

          {/* URL tab */}
          {tab === 'url' && (
            <div className="space-y-4">
              <div>
                <label className="text-xs font-medium mb-1.5 block" style={{ color: '#9ca3af' }}>
                  SWAGGER SPEC URL
                </label>
                <input
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://petstore3.swagger.io/api/v3/openapi.json"
                  className="w-full px-3 py-2.5 rounded-xl text-sm input-focus"
                  style={{
                    background: 'rgba(30,35,51,0.8)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    color: '#e8eaf2',
                    fontFamily: 'JetBrains Mono, monospace',
                  }}
                />
              </div>
              <button
                onClick={handleUrlIngest}
                disabled={!url || loading}
                className="w-full py-3 rounded-xl text-sm font-semibold transition-all"
                style={{
                  background: url && !loading ? 'linear-gradient(135deg, #3366ff, #1a44f5)' : 'rgba(51,102,255,0.3)',
                  color: 'white',
                }}
              >
                {loading ? 'Fetching & Processing...' : 'Fetch & Index Endpoints'}
              </button>
            </div>
          )}

          {/* Sources tab */}
          {tab === 'sources' && (
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {sources.length === 0 ? (
                <div className="text-center py-8">
                  <Database className="w-8 h-8 mx-auto mb-2" style={{ color: '#374151' }} />
                  <p className="text-sm" style={{ color: '#6b7280' }}>No sources ingested yet</p>
                </div>
              ) : (
                sources.map((src) => (
                  <div key={src}
                       className="flex items-center gap-3 px-3 py-2.5 rounded-xl"
                       style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
                    <CheckCircle className="w-4 h-4 flex-shrink-0" style={{ color: '#00e87a' }} />
                    <span className="text-sm flex-1 font-mono" style={{ color: '#d1d5db' }}>
                      {src}
                    </span>
                    <button
                      onClick={() => handleDelete(src)}
                      className="p-1.5 rounded-lg hover:bg-red-500/10 transition-colors"
                    >
                      <Trash2 className="w-3.5 h-3.5" style={{ color: '#ff4d6d' }} />
                    </button>
                  </div>
                ))
              )}
            </div>
          )}
        </motion.div>
      </motion.div>
    </AnimatePresence>
  )
}
