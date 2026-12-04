export type MessageRole = 'user' | 'assistant'

export interface ChatMessage {
  id: number | string
  role: MessageRole
  content: string
  created_at: string
  /** Local object URL preview for images uploaded in the current session */
  imagePreview?: string | null
  /** True while waiting for the backend to confirm an optimistic message */
  pending?: boolean
}

export interface SignUpPayload {
  name: string
  email: string
  password: string
  confirm_password: string
}

export interface SignInPayload {
  name: string
  password: string
}

export interface AuthTokenResponse {
  message: string
  token: string
}

export interface MessageResponse {
  message: string
}

export interface ReplyResponse {
  reply: string
}

export interface HistoryResponse {
  messages: ChatMessage[]
}

export interface ApiErrorShape {
  data?: {
    error?: string
  }
  status?: number
  statusCode?: number
  message?: string
}
