import { marked } from 'marked'
import DOMPurify from 'dompurify'

marked.setOptions({
  breaks: true,
  gfm: true
})

export function useMarkdown() {
  function renderMarkdown(text: string): string {
    const rawHtml = marked.parse(text, { async: false })
    if (import.meta.client) {
      return DOMPurify.sanitize(rawHtml)
    }
    return ''
  }

  return {
    renderMarkdown
  }
}
