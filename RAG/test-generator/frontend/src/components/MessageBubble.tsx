import React from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { Bot, User, HelpCircle, BookOpen } from 'lucide-react'
import type { Message } from '../store'
import TestCasePanel from './TestCasePanel'
import AgentTrace from './AgentTrace'

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 px-1 py-2">
      <div className="w-1.5 h-1.5 rounded-full dot-1" style={{ background: '#3366ff' }} />
      <div className="w-1.5 h-1.5 rounded-full dot-2" style={{ background: '#3366ff' }} />
      <div className="w-1.5 h-1.5 rounded-full dot-3" style={{ background: '#3366ff' }} />
    </div>
  )
}

interface MessageBubbleProps {
  message: Message
}

export default function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user'
  const isLoading = message.isLoading

  return (
    <div className={`flex gap-3 msg-appear ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
      {/* Avatar */}
      <div
        className="w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 mt-0.5"
        style={{
          background: isUser
            ? 'linear-gradient(135deg, #252b3d, #1e2333)'
            : 'linear-gradient(135deg, #1a44f5, #3366ff)',
          border: isUser
            ? '1px solid rgba(255,255,255,0.08)'
            : '1px solid rgba(51,102,255,0.3)',
        }}
      >
        {isUser
          ? <User className="w-4 h-4 text-gray-400" />
          : <Bot className="w-4 h-4 text-white" />}
      </div>

      {/* Content */}
      <div className={`flex flex-col gap-1.5 max-w-[85%] ${isUser ? 'items-end' : 'items-start'}`}>
        {/* Timestamp */}
        <span className="text-xs px-1" style={{ color: '#374151' }}>
          {isUser ? 'You' : 'TestGen AI'} ·{' '}
          {new Date(message.timestamp).toLocaleTimeString([], {
            hour: '2-digit', minute: '2-digit',
          })}
        </span>

        {/* Bubble */}
        <div
          className="rounded-2xl px-4 py-3"
          style={{
            background: isUser
              ? 'linear-gradient(135deg, #1e2845, #1a2040)'
              : '#13161e',
            border: isUser
              ? '1px solid rgba(51,102,255,0.2)'
              : '1px solid rgba(255,255,255,0.05)',
            maxWidth: '100%',
          }}
        >
          {isLoading ? (
            <TypingIndicator />
          ) : (
            <>
              {/* Clarification indicator */}
              {message.clarification_needed && (
                <div className="flex items-center gap-2 mb-2 pb-2"
                     style={{ borderBottom: '1px solid rgba(255,179,71,0.15)' }}>
                  <HelpCircle className="w-3.5 h-3.5 flex-shrink-0"
                              style={{ color: '#ffb347' }} />
                  <span className="text-xs font-medium" style={{ color: '#ffb347' }}>
                    Clarification needed
                  </span>
                </div>
              )}

              {/* Markdown content */}
              <div className="prose-custom text-sm leading-relaxed"
                   style={{ color: '#d1d5db' }}>
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    code({ node, className, children, ...props }: any) {
                      const match = /language-(\w+)/.exec(className || '')
                      const inline = !match
                      return inline ? (
                        <code
                          className="px-1.5 py-0.5 rounded text-xs font-mono"
                          style={{
                            background: 'rgba(51,102,255,0.15)',
                            color: '#598dff',
                          }}
                          {...props}
                        >
                          {children}
                        </code>
                      ) : (
                        <SyntaxHighlighter
                          style={oneDark as any}
                          language={match[1]}
                          PreTag="div"
                          customStyle={{
                            borderRadius: '8px',
                            fontSize: '12px',
                            margin: '8px 0',
                          }}
                        >
                          {String(children).replace(/\n$/, '')}
                        </SyntaxHighlighter>
                      )
                    },
                    p: ({ children }) => (
                      <p className="mb-2 last:mb-0">{children}</p>
                    ),
                    ul: ({ children }) => (
                      <ul className="my-2 space-y-1 list-none pl-0">{children}</ul>
                    ),
                    li: ({ children }) => (
                      <li className="flex items-start gap-2">
                        <span style={{ color: '#3366ff' }} className="mt-1.5 text-xs">▸</span>
                        <span>{children}</span>
                      </li>
                    ),
                    strong: ({ children }) => (
                      <strong className="font-semibold" style={{ color: '#e8eaf2' }}>
                        {children}
                      </strong>
                    ),
                    a: ({ children, href }) => (
                      <a href={href} target="_blank" rel="noopener"
                         className="underline" style={{ color: '#598dff' }}>
                        {children}
                      </a>
                    ),
                  }}
                >
                  {message.content}
                </ReactMarkdown>
              </div>

              {/* Sources */}
              {message.sources && message.sources.length > 0 && (
                <div className="mt-3 pt-2.5"
                     style={{ borderTop: '1px solid rgba(255,255,255,0.05)' }}>
                  <div className="flex items-center gap-1.5 mb-2">
                    <BookOpen className="w-3 h-3" style={{ color: '#6b7280' }} />
                    <span className="text-xs" style={{ color: '#6b7280' }}>
                      Sources consulted
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {message.sources.slice(0, 5).map((src, i) => (
                      <span key={i}
                            className="px-2 py-0.5 rounded-md text-xs font-mono"
                            style={{
                              background: 'rgba(255,255,255,0.04)',
                              color: '#4b5563',
                              border: '1px solid rgba(255,255,255,0.06)',
                            }}>
                        {src.method} {src.path}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Agent trace (outside bubble) */}
        {!isUser && !isLoading && message.agent_trace && message.agent_trace.length > 0 && (
          <div className="w-full max-w-full">
            <AgentTrace steps={message.agent_trace} />
          </div>
        )}

        {/* Test cases (outside bubble, full width) */}
        {!isUser && !isLoading && message.test_cases && message.test_cases.length > 0 && (
          <div className="w-full max-w-full">
            <TestCasePanel testCases={message.test_cases} />
          </div>
        )}
      </div>
    </div>
  )
}
