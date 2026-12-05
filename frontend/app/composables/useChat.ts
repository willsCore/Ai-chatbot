import type { ChatMessage, HistoryResponse, ReplyResponse } from '~/types/chat'

export function useChat() {
  const { apiFetch } = useApi()
  const toast = useToast()

  const messages = ref<ChatMessage[]>([])
  const loadingHistory = ref(false)
  const sending = ref(false)
  const objectUrls: string[] = []

  function cleanupObjectUrls() {
    for (const url of objectUrls) {
      URL.revokeObjectURL(url)
    }
    objectUrls.length = 0
  }

  async function loadHistory() {
    loadingHistory.value = true
    try {
      const res = await apiFetch<HistoryResponse>('/api/history')
      messages.value = res.messages
    } catch (err) {
      toast.add({
        title: extractApiError(err, 'Unable to load chat history'),
        color: 'error'
      })
    } finally {
      loadingHistory.value = false
    }
  }

  async function sendText(rawText: string): Promise<boolean> {
    const text = rawText.trim()
    if (!text || sending.value) {
      return false
    }

    const tempId = `temp-user-${Date.now()}`
    const optimistic: ChatMessage = {
      id: tempId,
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
      pending: true
    }

    messages.value.push(optimistic)
    sending.value = true

    try {
      const res = await apiFetch<ReplyResponse>('/api/chat', {
        method: 'POST',
        body: { message: text }
      })
      const idx = messages.value.findIndex(m => m.id === tempId)
      if (idx !== -1 && messages.value[idx]) {
        messages.value[idx].pending = false
      }
      messages.value.push({
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: res.reply,
        created_at: new Date().toISOString()
      })
      return true
    } catch (err) {
      messages.value = messages.value.filter(m => m.id !== tempId)
      toast.add({
        title: extractApiError(err, 'Failed to send message'),
        color: 'error'
      })
      return false
    } finally {
      sending.value = false
    }
  }

  async function sendVision(file: File, rawQuestion: string): Promise<boolean> {
    if (sending.value) {
      return false
    }

    const question = rawQuestion.trim() || 'Describe this image in detail.'
    const previewUrl = URL.createObjectURL(file)
    objectUrls.push(previewUrl)

    const tempId = `temp-vision-${Date.now()}`
    const optimistic: ChatMessage = {
      id: tempId,
      role: 'user',
      content: `[Image: ${file.name}]\n${question}`,
      created_at: new Date().toISOString(),
      imagePreview: previewUrl,
      pending: true
    }

    messages.value.push(optimistic)
    sending.value = true

    const formData = new FormData()
    formData.append('image', file)
    formData.append('question', question)

    try {
      const res = await apiFetch<ReplyResponse>('/api/vision', {
        method: 'POST',
        body: formData
      })
      const idx = messages.value.findIndex(m => m.id === tempId)
      if (idx !== -1 && messages.value[idx]) {
        messages.value[idx].pending = false
      }
      messages.value.push({
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: res.reply,
        created_at: new Date().toISOString()
      })
      return true
    } catch (err) {
      messages.value = messages.value.filter(m => m.id !== tempId)
      toast.add({
        title: extractApiError(err, 'Failed to analyze image'),
        color: 'error'
      })
      return false
    } finally {
      sending.value = false
    }
  }

  onUnmounted(() => {
    cleanupObjectUrls()
  })

  return {
    messages,
    loadingHistory,
    sending,
    loadHistory,
    sendText,
    sendVision
  }
}
