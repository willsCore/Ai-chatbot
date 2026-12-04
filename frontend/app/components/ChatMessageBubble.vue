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
  <div
    :id="`msg-${message.id}`"
    class="group flex w-full gap-3"
    :class="isUser ? 'justify-end' : 'justify-start'"
  >
    <div
      v-if="!isUser"
      class="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary mt-0.5"
      aria-hidden="true"
    >
      <UIcon name="i-lucide-sparkles" class="size-4" />
    </div>

    <div
      class="flex flex-col gap-1 max-w-[85%] sm:max-w-[78%]"
      :class="isUser ? 'items-end' : 'items-start'"
    >
      <div
        class="rounded-2xl px-4 py-3 text-sm leading-relaxed"
        :class="isUser
          ? 'bg-primary text-inverted rounded-br-sm'
          : 'bg-elevated text-default border border-default rounded-bl-sm'"
      >
        <img
          v-if="message.imagePreview"
          :src="message.imagePreview"
          alt="Uploaded image preview"
          class="mb-2 max-h-56 rounded-lg object-contain"
        >

        <div
          v-else-if="isUser && parsedUserContent.imageLabel"
          class="mb-2 inline-flex items-center gap-1.5 rounded-md bg-default/15 px-2 py-1 text-xs font-medium"
        >
          <UIcon name="i-lucide-image" class="size-3.5 shrink-0" />
          <span>{{ parsedUserContent.imageLabel }}</span>
        </div>

        <ClientOnly v-if="!isUser">
          <!-- eslint-disable-next-line vue/no-v-html -->
          <div class="sage-markdown" v-html="renderedHtml" />
          <template #fallback>
            <p class="whitespace-pre-wrap">{{ message.content }}</p>
          </template>
        </ClientOnly>

        <p v-else class="whitespace-pre-wrap break-words">
          {{ parsedUserContent.text }}
        </p>
      </div>

      <div
        class="flex items-center gap-2 px-1 text-xs text-muted"
        :class="isUser ? 'flex-row-reverse' : 'flex-row'"
      >
        <span v-if="formattedTime">{{ formattedTime }}</span>
        <span v-if="message.pending" class="italic">Sending...</span>
        <UButton
          v-if="!isUser && !message.pending"
          :icon="copied ? 'i-lucide-check' : 'i-lucide-copy'"
          :label="copied ? 'Copied' : 'Copy'"
          size="xs"
          color="neutral"
          variant="ghost"
          :aria-label="copied ? 'Copied message' : 'Copy assistant reply'"
          class="opacity-70 sm:opacity-0 sm:group-hover:opacity-100 focus:opacity-100 transition-opacity"
          @click="copyMessage"
        />
      </div>
    </div>
  </div>
</template>
