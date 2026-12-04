import type { NitroFetchOptions, NitroFetchRequest } from 'nitropack'
import type { ApiErrorShape } from '~/types/chat'

export function useApi() {
  const config = useRuntimeConfig()
  const toast = useToast()
  const { token, clearSession } = useAuth()

  async function apiFetch<T>(
    path: string,
    options: NitroFetchOptions<NitroFetchRequest> = {}
  ): Promise<T> {
    const headers: Record<string, string> = {}
    if (options.headers) {
      Object.assign(headers, options.headers)
    }
    if (token.value) {
      headers.Authorization = `Bearer ${token.value}`
    }

    try {
      return await $fetch<T>(`${config.public.apiBase}${path}`, {
        ...options,
        headers
      })
    } catch (err) {
      const apiErr = err as ApiErrorShape | undefined
      const status = apiErr?.status ?? apiErr?.statusCode
      if (status === 401) {
        clearSession()
        toast.add({
          title: 'Session expired',
          description: 'Please log in again to continue.',
          color: 'warning'
        })
        await navigateTo('/signin')
      }
      throw err
    }
  }

  return {
    apiFetch
  }
}
