import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('vmail_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('vmail_token')
      localStorage.removeItem('vmail_user')
      const currentPath = window.location.pathname
      if (currentPath !== '/login' && currentPath !== '/register') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(err)
  },
)

export interface User {
  id: number
  full_name: string
  email: string
  username: string
  phone: string | null
  age: number | null
  gender: string | null
  is_active: boolean
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface EmailPreview {
  id: string
  from_addr: string
  subject: string
  body_preview: string
  date: string | null
}

export interface EmailSummary {
  total: number
  unread: number
}

export interface VoiceResponse {
  text: string
  action: string
  data?: Record<string, unknown>
}

export interface FaceLoginResponse {
  access_token: string
  token_type: string
  user: User
  confidence: number
}

export interface LivenessResponse {
  is_live: boolean
  confidence: number
  reason: string
}

export interface FaceStatusResponse {
  registered: boolean
}

export interface FaceDetectionResponse {
  detected: boolean
  face_count: number
}

export interface AIComposeResult {
  subject: string
  body: string
}

export interface AISearchResult {
  results: EmailPreview[]
  total: number
}

export interface AIReplyOptions {
  options: Record<string, string>
}

export async function login(username: string, password: string): Promise<AuthResponse> {
  const { data } = await api.post('/auth/login', { username, password })
  return data
}

export async function register(userData: {
  full_name: string
  email?: string
  username?: string
  password?: string
  phone?: string
  age?: number
  gender?: string
}): Promise<AuthResponse> {
  const { data } = await api.post('/auth/register', userData)
  return data
}

export async function registerWithFace(frames: string[], full_name: string, phone?: string): Promise<AuthResponse> {
  const { data } = await api.post('/auth/register-face', { frames, full_name, phone })
  return data
}

export async function getProfile(): Promise<User> {
  const { data } = await api.get('/auth/me')
  return data
}

export async function getInbox(limit = 10): Promise<EmailPreview[]> {
  const { data } = await api.get(`/email/inbox?limit=${limit}`)
  return data
}

export async function getEmailSummary(): Promise<EmailSummary> {
  const { data } = await api.get('/email/summary')
  return data
}

export async function sendEmail(to: string, subject: string, body: string): Promise<void> {
  await api.post('/email/send', { to, subject, body })
}

export async function deleteEmail(subject: string): Promise<{ count: number }> {
  const { data } = await api.delete(`/email/delete/${encodeURIComponent(subject)}`)
  return data
}

export async function sendVoiceCommand(text: string): Promise<VoiceResponse> {
  const { data } = await api.post('/email/voice-command', { text })
  return data
}

export async function loginWithFace(image: string): Promise<FaceLoginResponse> {
  const { data } = await api.post('/face/login', { image })
  return data
}

export async function registerFace(frames: string[]): Promise<{ success: boolean; message: string }> {
  const { data } = await api.post('/face/register', { frames })
  return data
}

export async function checkLiveness(image: string): Promise<LivenessResponse> {
  const { data } = await api.post('/face/liveness', { image })
  return data
}

export async function getFaceStatus(): Promise<FaceStatusResponse> {
  const { data } = await api.get('/face/status')
  return data
}

export async function deregisterFace(): Promise<{ message: string }> {
  const { data } = await api.delete('/face/deregister')
  return data
}

export async function detectFaceQuick(image: string): Promise<FaceDetectionResponse> {
  const { data } = await api.post('/face/detect', { image })
  return data
}

export async function aiCompose(
  recipient: string,
  subjectHint: string,
  bodyHint: string,
  language = 'english',
  tone = 'professional',
): Promise<AIComposeResult> {
  const { data } = await api.post('/email/ai/compose', {
    recipient,
    subject_hint: subjectHint,
    body_hint: bodyHint,
    language,
    tone,
  })
  return data
}

export async function aiReply(
  originalEmail: string,
  replyIntent: string,
  tone = 'professional',
): Promise<{ reply: string }> {
  const { data } = await api.post('/email/ai/reply', {
    original_email: originalEmail,
    reply_intent: replyIntent,
    tone,
  })
  return data
}

export async function aiReplyOptions(
  originalEmail: string,
): Promise<AIReplyOptions> {
  const { data } = await api.post('/email/ai/reply-options', {
    original_email: originalEmail,
    reply_intent: 'Reply appropriately',
  })
  return data
}

export async function aiSearch(query: string, limit = 20): Promise<AISearchResult> {
  const { data } = await api.post('/email/ai/search', { query, limit })
  return data
}

export async function aiSummarize(body: string): Promise<{ summary: string }> {
  const { data } = await api.post('/email/ai/summarize', { body })
  return data
}

export default api
