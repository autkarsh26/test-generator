import React, { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { ChevronDown, ChevronRight, Copy, CheckCircle, Tag, Shield,
         Zap, AlertTriangle, Activity, FileCode } from 'lucide-react'
import toast from 'react-hot-toast'
import type { TestCase } from '../store'

const TYPE_CONFIG: Record<string, { label: string; color: string; bg: string; icon: React.ReactNode }> = {
  positive: {
    label: 'Positive',
    color: '#00e87a',
    bg: 'rgba(0,232,122,0.08)',
    icon: <CheckCircle className="w-3.5 h-3.5" />,
  },
  negative: {
    label: 'Negative',
    color: '#ff4d6d',
    bg: 'rgba(255,77,109,0.08)',
    icon: <AlertTriangle className="w-3.5 h-3.5" />,
  },
  edge: {
    label: 'Edge Case',
    color: '#ffb347',
    bg: 'rgba(255,179,71,0.08)',
    icon: <Activity className="w-3.5 h-3.5" />,
  },
  security: {
    label: 'Security',
    color: '#b24bff',
    bg: 'rgba(178,75,255,0.08)',
    icon: <Shield className="w-3.5 h-3.5" />,
  },
  contract: {
    label: 'Contract',
    color: '#00d4ff',
    bg: 'rgba(0,212,255,0.08)',
    icon: <FileCode className="w-3.5 h-3.5" />,
  },
  performance: {
    label: 'Performance',
    color: '#3366ff',
    bg: 'rgba(51,102,255,0.08)',
    icon: <Zap className="w-3.5 h-3.5" />,
  },
}

const METHOD_COLORS: Record<string, { bg: string; text: string }> = {
  GET:    { bg: 'rgba(0,232,122,0.12)', text: '#00e87a' },
  POST:   { bg: 'rgba(51,102,255,0.15)', text: '#598dff' },
  PUT:    { bg: 'rgba(255,179,71,0.12)', text: '#ffb347' },
  PATCH:  { bg: 'rgba(178,75,255,0.12)', text: '#b24bff' },
  DELETE: { bg: 'rgba(255,77,109,0.12)', text: '#ff4d6d' },
}

function JsonBlock({ data }: { data: any }) {
  const [copied, setCopied] = useState(false)
  const text = JSON.stringify(data, null, 2)

  const copy = () => {
    navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="relative group">
      <pre
        className="text-xs p-3 rounded-lg overflow-x-auto code-block"
        style={{
          background: 'rgba(10,11,15,0.6)',
          border: '1px solid rgba(255,255,255,0.06)',
          color: '#a8b4d8',
        }}
      >
        {text}
      </pre>
      <button
        onClick={copy}
        className="absolute top-2 right-2 p-1.5 rounded opacity-0 group-hover:opacity-100 transition-opacity"
        style={{ background: 'rgba(255,255,255,0.08)' }}
      >
        {copied
          ? <CheckCircle className="w-3 h-3 text-green-400" />
          : <Copy className="w-3 h-3 text-gray-400" />}
      </button>
    </div>
  )
}

function SingleTestCase({ tc, index }: { tc: TestCase; index: number }) {
  const [expanded, setExpanded] = useState(false)
  const cfg = TYPE_CONFIG[tc.type] || TYPE_CONFIG.positive
  const methodCfg = METHOD_COLORS[tc.method] || { bg: 'rgba(255,255,255,0.08)', text: '#9ca3af' }

  const copyAll = () => {
    navigator.clipboard.writeText(JSON.stringify(tc, null, 2))
    toast.success('Test case copied!')
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className="rounded-xl overflow-hidden"
      style={{
        background: 'rgba(18,22,34,0.8)',
        border: `1px solid rgba(255,255,255,0.06)`,
        borderLeft: `3px solid ${cfg.color}`,
      }}
    >
      {/* Header */}
      <div
        className="flex items-center gap-3 p-3.5 cursor-pointer select-none hover:bg-white/[0.02] transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="text-gray-400 flex-shrink-0">
          {expanded
            ? <ChevronDown className="w-4 h-4" />
            : <ChevronRight className="w-4 h-4" />}
        </div>

        {/* TC ID */}
        <span className="text-xs font-mono font-bold flex-shrink-0"
              style={{ color: cfg.color }}>
          {tc.id}
        </span>

        {/* Method badge */}
        <span className="px-2 py-0.5 rounded text-xs font-mono font-bold flex-shrink-0"
              style={{ background: methodCfg.bg, color: methodCfg.text }}>
          {tc.method}
        </span>

        {/* Endpoint */}
        <span className="text-xs font-mono flex-shrink-0 hidden sm:block"
              style={{ color: '#6b7280' }}>
          {tc.endpoint}
        </span>

        {/* Title */}
        <span className="text-sm font-medium flex-1 truncate" style={{ color: '#d1d5db' }}>
          {tc.title}
        </span>

        {/* Type badge */}
        <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium flex-shrink-0"
              style={{ background: cfg.bg, color: cfg.color }}>
          {cfg.icon}
          {cfg.label}
        </span>

        <button
          onClick={(e) => { e.stopPropagation(); copyAll() }}
          className="p-1.5 rounded opacity-50 hover:opacity-100 transition-opacity flex-shrink-0"
          style={{ background: 'rgba(255,255,255,0.06)' }}
          title="Copy test case"
        >
          <Copy className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Expanded Content */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-4 space-y-3"
                 style={{ borderTop: '1px solid rgba(255,255,255,0.04)' }}>
              
              {/* Description */}
              {tc.description && (
                <div className="pt-3">
                  <p className="text-xs font-medium mb-1" style={{ color: '#6b7280' }}>
                    DESCRIPTION
                  </p>
                  <p className="text-sm" style={{ color: '#9ca3af' }}>{tc.description}</p>
                </div>
              )}

              {/* Preconditions */}
              {tc.preconditions?.length > 0 && (
                <div>
                  <p className="text-xs font-medium mb-1" style={{ color: '#6b7280' }}>
                    PRECONDITIONS
                  </p>
                  <ul className="space-y-1">
                    {tc.preconditions.map((p, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm" style={{ color: '#9ca3af' }}>
                        <span style={{ color: cfg.color }} className="mt-0.5">•</span>
                        {p}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {/* Request */}
                <div>
                  <p className="text-xs font-medium mb-1" style={{ color: '#6b7280' }}>
                    REQUEST
                  </p>
                  <JsonBlock data={tc.request} />
                </div>

                {/* Expected Response */}
                <div>
                  <p className="text-xs font-medium mb-1" style={{ color: '#6b7280' }}>
                    EXPECTED RESPONSE
                  </p>
                  <JsonBlock data={tc.expected_response} />
                </div>
              </div>

              {/* Assertions */}
              {tc.assertions?.length > 0 && (
                <div>
                  <p className="text-xs font-medium mb-1" style={{ color: '#6b7280' }}>
                    ASSERTIONS
                  </p>
                  <div className="space-y-1">
                    {tc.assertions.map((a, i) => (
                      <div key={i} className="flex items-start gap-2">
                        <CheckCircle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0"
                                     style={{ color: '#00e87a' }} />
                        <span className="text-xs" style={{ color: '#9ca3af' }}>{a}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tags */}
              {tc.tags?.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {tc.tags.map((tag) => (
                    <span key={tag}
                          className="flex items-center gap-1 px-2 py-0.5 rounded text-xs"
                          style={{
                            background: 'rgba(255,255,255,0.05)',
                            color: '#6b7280',
                            border: '1px solid rgba(255,255,255,0.06)',
                          }}>
                      <Tag className="w-2.5 h-2.5" />
                      {tag}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}

interface TestCasePanelProps {
  testCases: TestCase[]
}

export default function TestCasePanel({ testCases }: TestCasePanelProps) {
  const [filter, setFilter] = useState<string>('all')

  const types = ['all', ...Array.from(new Set(testCases.map((tc) => tc.type)))]
  const filtered = filter === 'all' ? testCases : testCases.filter((tc) => tc.type === filter)

  const copyAll = () => {
    navigator.clipboard.writeText(JSON.stringify(testCases, null, 2))
    toast.success(`Copied ${testCases.length} test cases!`)
  }

  return (
    <div className="mt-3 space-y-2">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FileCode className="w-4 h-4" style={{ color: '#3366ff' }} />
          <span className="text-sm font-semibold" style={{ color: '#e8eaf2' }}>
            {testCases.length} Test Case{testCases.length !== 1 ? 's' : ''}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {/* Filter pills */}
          <div className="flex gap-1">
            {types.map((t) => {
              const cfg = t === 'all' ? null : TYPE_CONFIG[t]
              return (
                <button
                  key={t}
                  onClick={() => setFilter(t)}
                  className="px-2.5 py-1 rounded-full text-xs font-medium transition-all"
                  style={{
                    background: filter === t
                      ? (cfg?.bg || 'rgba(51,102,255,0.15)')
                      : 'rgba(255,255,255,0.04)',
                    color: filter === t ? (cfg?.color || '#598dff') : '#6b7280',
                    border: `1px solid ${filter === t ? (cfg?.color || '#3366ff') + '40' : 'rgba(255,255,255,0.06)'}`,
                  }}
                >
                  {t === 'all' ? 'All' : TYPE_CONFIG[t]?.label || t}
                </button>
              )
            })}
          </div>

          <button
            onClick={copyAll}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all hover:bg-white/10"
            style={{
              background: 'rgba(51,102,255,0.1)',
              color: '#3366ff',
              border: '1px solid rgba(51,102,255,0.2)',
            }}
          >
            <Copy className="w-3.5 h-3.5" />
            Export JSON
          </button>
        </div>
      </div>

      {/* Test cases list */}
      <div className="space-y-2">
        {filtered.map((tc, i) => (
          <SingleTestCase key={tc.id || i} tc={tc} index={i} />
        ))}
      </div>
    </div>
  )
}
