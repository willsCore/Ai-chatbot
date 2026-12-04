import type {
  ApiErrorShape,
  AuthTokenResponse,
  MessageResponse,
  SignInPayload,
  SignUpPayload
} from '~/types/chat'

export function extractApiError(err: unknown, fallback = 'Something went wrong'): string {
  const apiErr = err as ApiErrorShape | undefined
  if (apiErr?.data?.error && typeof apiErr.data.error === 'string') {
    return apiErr.data.error
  }
  const status = apiErr?.status ?? apiErr?.statusCode
  if (status === 413) {
    return 'Image file is too large (max 5 MB)'
  }
  if (status === 429) {
    return 'Too many requests, please try again later'
  }
  if (status === 503) {
    return 'Database service unavailable'
  }
  return fallback
}

export function useAuth() {
  const config = useRuntimeConfig()
  const token = useCookie<string | null>('chatbot_token', {
    maxAge: 60 * 60,
    sameSite: 'lax',
    default: () => null
  })

  const isAuthenticated = computed(() => Boolean(token.value))

  function clearSession() {
    token.value = null
  }

  async function signUp(payload: SignUpPayload): Promise<MessageResponse> {
    return await $fetch<MessageResponse>(`${config.public.apiBase}/api/signup`, {
      method: 'POST',
      body: payload
    })
  }

  async function signIn(payload: SignInPayload): Promise<AuthTokenResponse> {
    const res = await $fetch<AuthTokenResponse>(`${config.public.apiBase}/api/signin`, {
      method: 'POST',
      body: payload
    })
    token.value = res.token
    return res
  }

  async function signOut() {
    if (token.value) {
      try {
        await $fetch(`${config.public.apiBase}/api/signout`, {
          method: 'POST',
          headers: { Authorization: `Bearer ${token.value}` }
        })
      } catch {
        // Even if the token already expired, still clear the local session
      }
    }
    clearSession()
    await navigateTo('/signin')
  }

  return {
    token,
    isAuthenticated,
    clearSession,
    signUp,
    signIn,
    signOut
  }
}
