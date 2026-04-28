import React, { useState } from 'react'
import { ChevronDown, ChevronRight, CheckCircle, XCircle, Clock, Cpu } from 'lucide-react'
import type { AgentStep } from '../store'

const STATUS_STYLE: Record<string, { color: string; icon: React.ReactNode }> = {
  done:    { color: '#00e87a', icon: <CheckCircle className="w-3 h-3" /> },
  running: { color: '#ffb347', icon: <Clock className="w-3 h-3" /> },
  failed:  { color: '#ff4d6d', icon: <XCircle className="w-3 h-3" /> },
  pending: { color: '#6b7280', icon: <Clock className="w-3 h-3" /> },
}

interface AgentTraceProps {
  steps: AgentStep[]
}

export default function AgentTrace({ steps }: AgentTraceProps) {
  const [open, setOpen] = useState(false)
  if (!steps || steps.length === 0) return null

  const doneCount = steps.filter((s) => s.status === 'done').length
  const hasError = steps.some((s) => s.status === 'failed')

  return (
    <div className="mt-2.5 rounded-xl overflow-hidden"
         style={{
           background: 'rgba(10,11,15,0.5)',
           border: '1px solid rgba(255,255,255,0.05)',
         }}>
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-white/[0.02] transition-colors"
      >
        <Cpu className="w-3.5 h-3.5 flex-shrink-0" style={{ color: '#3366ff' }} />
        <span className="text-xs font-medium flex-1" style={{ color: '#6b7280' }}>
          Agent Pipeline ·{' '}
          <span style={{ color: hasError ? '#ff4d6d' : '#00e87a' }}>
            {doneCount}/{steps.length} agents
          </span>
        </span>
        {open
          ? <ChevronDown className="w-3.5 h-3.5 text-gray-600" />
          : <ChevronRight className="w-3.5 h-3.5 text-gray-600" />}
      </button>

      {open && (
        <div className="px-3 pb-3 space-y-1.5"
             style={{ borderTop: '1px solid rgba(255,255,255,0.04)' }}>
          {steps.map((step, i) => {
            const style = STATUS_STYLE[step.status] || STATUS_STYLE.pending
            return (
              <div key={i} className="flex items-start gap-2.5 pt-2">
                <div className="flex-shrink-0 mt-0.5" style={{ color: style.color }}>
                  {style.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-medium" style={{ color: '#d1d5db' }}>
                      {step.agent}
                    </span>
                    <span className="text-xs px-1.5 py-0.5 rounded font-mono"
                          style={{
                            background: style.color + '15',
                            color: style.color,
                          }}>
                      {step.status}
                    </span>
                  </div>
                  {step.detail && (
                    <p className="text-xs mt-0.5 truncate" style={{ color: '#4b5563' }}>
                      {step.detail}
                    </p>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
