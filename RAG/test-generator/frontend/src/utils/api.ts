import axios from 'axios'
import { useAuthStore } from '../store'

const BASE_URL = '/api/v1'

const api = axios.create({ baseURL: BASE_URL })

// Attach token to all requests
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle 401 — clear auth
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      useAuthStore.getState().clearAuth()
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ── Auth ──────────────────────────────────────────────────────────────────────

export const login = async (username: string, password: string, rememberMe: boolean) => {
  const res = await api.post('/auth/login', { username, password, remember_me: rememberMe })
  return res.data
}

export const logout = async () => {
  await api.post('/auth/logout')
}

// ── Sessions ──────────────────────────────────────────────────────────────────

export const createSession = async () => {
  const res = await api.post('/chat/session')
  return res.data
}

export const getSession = async (sessionId: string) => {
  const res = await api.get(`/chat/session/${sessionId}`)
  return res.data
}

export const deleteSession = async (sessionId: string) => {
  await api.delete(`/chat/session/${sessionId}`)
}

// ── Chat ──────────────────────────────────────────────────────────────────────

export const sendMessage = async (sessionId: string, message: string) => {
  const res = await api.post('/chat/message', { session_id: sessionId, message })
  return res.data
}

// ── Ingest ────────────────────────────────────────────────────────────────────

export const ingestSwaggerFile = async (file: File, sourceName: string) => {
  const form = new FormData()
  form.append('file', file)
  form.append('source_name', sourceName)
  const res = await api.post('/ingest/swagger', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}

export const ingestSwaggerUrl = async (url: string, sourceName: string) => {
  const res = await api.post('/ingest/swagger/url', {
    source_type: 'swagger',
    source_url: url,
    source_name: sourceName,
  })
  return res.data
}

export const listSources = async () => {
  const res = await api.get('/ingest/sources')
  return res.data
}

export const deleteSource = async (sourceName: string) => {
  await api.delete(`/ingest/swagger/${encodeURIComponent(sourceName)}`)
}

export default api
