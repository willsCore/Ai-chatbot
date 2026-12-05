<script setup lang="ts">
import type { ChatMessage } from '~/types/chat'

const props = defineProps<{
  message: ChatMessage
}>()

const { renderMarkdown } = useMarkdown()
const copied = ref(false)
let copyTimer: ReturnType<typeof setTimeout> | null = null

const isUser = computed(() => props.message.role === 'user')

// Parse persisted vision messages saved as "[Image: filename.png]\nQuestion..."
const parsedUserContent = computed(() => {
  const match = props.message.content.match(/^\[Image:\s*([^\]]+)\]\n?([\s\S]*)$/)
  if (match) {
    return {
      imageLabel: match[1]?.trim() || 'Uploaded image',
      text: match[2]?.trim() || ''
    }
  }
  return {
    imageLabel: null,
    text: props.message.content
  }
})

const renderedHtml = computed(() => {
  if (isUser.value) {
    return ''
  }
  return renderMarkdown(props.message.content)
})

const formattedTime = computed(() => {
  if (!props.message.created_at) {
    return ''
  }
  const date = new Date(props.message.created_at)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
})

async function copyMessage() {
  if (!import.meta.client || !navigator.clipboard) {
    return
  }
  try {
    await navigator.clipboard.writeText(props.message.content)
    copied.value = true
    if (copyTimer) {
      clearTimeout(copyTimer)
    }
    copyTimer = setTimeout(() => {
      copied.value = false
    }, 1800)
  } catch {
    // Ignore clipboard permission errors silently
  }
}

onUnmounted(() => {
  if (copyTimer) {
    clearTimeout(copyTimer)
  }
})
</script>

<template>
  <!-- User Turn: ChatGPT-style compact right-aligned pill -->
  <div
    v-if="isUser"
    :id="`msg-${message.id}`"
    class="flex w-full justify-end scroll-mt-6"
  >
    <div class="flex max-w-[88%] flex-col items-end gap-1 sm:max-w-[72%]">
      <div class="rounded-3xl bg-[var(--charcoal-bg)] border border-[var(--navbar-border)] px-3.5 py-2.5 text-sm leading-relaxed text-[var(--pure-white)] sm:px-4 sm:text-[15px]">
        <img
          v-if="message.imagePreview"
          :src="message.imagePreview"
          alt="Uploaded image preview"
          class="mb-2 max-h-60 rounded-2xl object-contain"
        >

        <div
          v-else-if="parsedUserContent.imageLabel"
          class="mb-2 inline-flex items-center gap-1.5 rounded-full border border-[var(--electric-blue)]/40 bg-[var(--deep-black)]/70 px-2.5 py-0.5 font-tech text-[11px] text-[var(--electric-blue)]"
        >
          <UIcon name="i-lucide-image" class="size-3.5 shrink-0" />
          <span>{{ parsedUserContent.imageLabel }}</span>
        </div>

        <p class="whitespace-pre-wrap break-words">
          {{ parsedUserContent.text }}
        </p>
      </div>

      <span
        v-if="message.pending"
        class="px-2 font-tech text-[10px] text-[var(--circuit-green)]"
      >
        Sending...
      </span>
    </div>
  </div>

  <!-- Assistant Turn: ChatGPT-style clean unboxed document stream -->
  <div
    v-else
    :id="`msg-${message.id}`"
    class="group flex w-full items-start gap-2.5 sm:gap-3.5 scroll-mt-6"
  >
    <div
      class="mt-1 flex size-7 shrink-0 items-center justify-center rounded-full border border-[var(--accent-green)]/45 bg-[var(--charcoal-bg)] text-[var(--accent-green)]"
      aria-hidden="true"
    >
      <svg class="size-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <circle cx="12" cy="5" r="2.2" />
        <circle cx="5" cy="18" r="2.2" />
        <circle cx="19" cy="18" r="2.2" />
        <path d="M12 7.2V12m0 0-5.3 4.3M12 12l5.3 4.3" stroke-linecap="round" />
      </svg>
    </div>

    <div class="min-w-0 flex-1 overflow-hidden space-y-2">
      <div class="text-sm leading-7 text-[var(--pure-white)] sm:text-[15px]">
        <ClientOnly>
          <!-- eslint-disable-next-line vue/no-v-html -->
          <div class="sage-markdown" v-html="renderedHtml" />
          <template #fallback>
            <p class="whitespace-pre-wrap">{{ message.content }}</p>
          </template>
        </ClientOnly>
      </div>

      <div class="flex items-center gap-2 text-xs text-[var(--light-grey)]">
        <button
          type="button"
          :aria-label="copied ? 'Copied message' : 'Copy reply'"
          class="inline-flex items-center gap-1 rounded-md p-1 text-[var(--light-grey)] cursor-pointer transition-colors hover:bg-[var(--charcoal-bg)] hover:text-[var(--pure-white)]"
          @click="copyMessage"
        >
          <UIcon :name="copied ? 'i-lucide-check' : 'i-lucide-copy'" class="size-3.5" />
          <span v-if="copied" class="font-tech text-[11px] text-[var(--circuit-green)]">Copied</span>
        </button>
        <span v-if="formattedTime" class="font-tech text-[11px] opacity-70">
          {{ formattedTime }}
        </span>
      </div>
    </div>
  </div>
</template>
