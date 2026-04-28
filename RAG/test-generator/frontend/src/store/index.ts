import { create } from 'zustand'
import { persist } from 'zustand/middleware'

// ── Types ────────────────────────────────────────────────────────────────────

export interface AgentStep {
  agent: string
  status: string
  detail?: string
}

export interface TestCase {
  id: string
  title: string
  type: string
  endpoint: string
  method: string
  description: string
  preconditions: string[]
  request: Record<string, any>
  expected_response: Record<string, any>
  assertions: string[]
  tags: string[]
}

export interface Source {
  path: string
  method: string
  api_title: string
  relevance: number
  operation_id: string
}

export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  agent_trace?: AgentStep[]
  sources?: Source[]
  test_cases?: TestCase[]
  clarification_needed?: boolean
  isLoading?: boolean
}

// ── Auth Store ────────────────────────────────────────────────────────────────

interface AuthState {
  token: string | null
  username: string | null
  isAuthenticated: boolean
  setAuth: (token: string, username: string) => void
  clearAuth: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      username: null,
      isAuthenticated: false,
      setAuth: (token, username) =>
        set({ token, username, isAuthenticated: true }),
      clearAuth: () =>
        set({ token: null, username: null, isAuthenticated: false }),
    }),
    {
      name: 'testgen-auth',
      partialize: (state) => ({
        token: state.token,
        username: state.username,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)

// ── Chat Store ────────────────────────────────────────────────────────────────

interface ChatState {
  sessionId: string | null
  messages: Message[]
  isTyping: boolean
  ingestedSources: string[]

  setSession: (id: string) => void
  clearSession: () => void
  addMessage: (msg: Message) => void
  updateLastMessage: (update: Partial<Message>) => void
  setTyping: (v: boolean) => void
  setIngestedSources: (sources: string[]) => void
  clearMessages: () => void
}

export const useChatStore = create<ChatState>((set) => ({
  sessionId: null,
  messages: [],
  isTyping: false,
  ingestedSources: [],

  setSession: (id) => set({ sessionId: id }),
  clearSession: () => set({ sessionId: null, messages: [] }),
  addMessage: (msg) =>
    set((state) => ({ messages: [...state.messages, msg] })),
  updateLastMessage: (update) =>
    set((state) => {
      const msgs = [...state.messages]
      const last = msgs[msgs.length - 1]
      if (last) msgs[msgs.length - 1] = { ...last, ...update }
      return { messages: msgs }
    }),
  setTyping: (v) => set({ isTyping: v }),
  setIngestedSources: (sources) => set({ ingestedSources: sources }),
  clearMessages: () => set({ messages: [] }),
}))
