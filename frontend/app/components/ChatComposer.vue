<script setup lang="ts">
const MAX_IMAGE_BYTES = 5 * 1024 * 1024
const ALLOWED_TYPES = new Set(['image/png', 'image/jpeg', 'image/gif', 'image/webp'])

const props = defineProps<{
  sending?: boolean
  placeholder?: string
}>()

const emit = defineEmits<{
  sendText: [text: string]
  sendVision: [file: File, question: string]
}>()

const toast = useToast()
const draft = ref('')
const selectedFile = ref<File | null>(null)
const previewUrl = ref<string | null>(null)
const isDragging = ref(false)
const fileInputRef = ref<HTMLInputElement | null>(null)
const textareaRef = ref<HTMLTextAreaElement | null>(null)

const { listening, toggle: toggleMic } = useVoiceInput((transcript) => {
  draft.value = draft.value.trim() ? `${draft.value.trim()} ${transcript}` : transcript
  autoResize()
})

const canSend = computed(() => !props.sending && (Boolean(draft.value.trim()) || Boolean(selectedFile.value)))

function autoResize() {
  nextTick(() => {
    const el = textareaRef.value
    if (!el) {
      return
    }
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 180)}px`
  })
}

function clearFile() {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = null
  }
  selectedFile.value = null
  if (fileInputRef.value) {
    fileInputRef.value.value = ''
  }
}

function attachFile(file: File | null | undefined) {
  if (!file) {
    return
  }
  if (!ALLOWED_TYPES.has(file.type)) {
    toast.add({
      title: 'Unsupported image format',
      description: 'Please upload a PNG, JPEG, GIF, or WebP image.',
      color: 'error'
    })
    return
  }
  if (file.size > MAX_IMAGE_BYTES) {
    toast.add({
      title: 'Image file is too large (max 5 MB)',
      color: 'error'
    })
    return
  }

  clearFile()
  selectedFile.value = file
  previewUrl.value = URL.createObjectURL(file)
}

function openFilePicker() {
  fileInputRef.value?.click()
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  attachFile(input.files?.[0])
}

function onDrop(event: DragEvent) {
  isDragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) {
    attachFile(file)
  }
}

function onPaste(event: ClipboardEvent) {
  const file = event.clipboardData?.files?.[0]
  if (file && file.type.startsWith('image/')) {
    event.preventDefault()
    attachFile(file)
  }
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    submit()
  }
}

function submit() {
  if (!canSend.value) {
    return
  }
  const text = draft.value.trim()
  if (selectedFile.value) {
    const file = selectedFile.value
    clearFile()
    draft.value = ''
    autoResize()
    emit('sendVision', file, text)
    return
  }

  draft.value = ''
  autoResize()
  emit('sendText', text)
}

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

onUnmounted(() => {
  clearFile()
})

defineExpose({
  focus: () => textareaRef.value?.focus()
})
</script>

<template>
  <div
    class="w-full max-w-3xl mx-auto"
    @dragover.prevent="isDragging = true"
    @dragleave.prevent="isDragging = false"
    @drop.prevent="onDrop"
  >
    <div
      class="rounded-3xl border bg-[var(--navbar-bg)] backdrop-blur-md px-3 pt-2.5 pb-2 sm:px-4 sm:pt-3 sm:pb-2.5 shadow-[0_8px_30px_rgba(0,0,0,0.28)] transition-all"
      :class="isDragging
        ? 'border-[var(--accent-green)] ring-2 ring-[var(--accent-green)]/30'
        : 'border-[var(--navbar-border)] focus-within:border-[var(--accent-green)]/60'"
    >
      <!-- Attached Image Preview Chip -->
      <div
        v-if="selectedFile && previewUrl"
        class="mb-2.5 inline-flex max-w-full items-center gap-2.5 rounded-2xl border border-[var(--navbar-border)] bg-[var(--deep-black)]/70 p-1.5 pr-3"
      >
        <img
          :src="previewUrl"
          alt="Selected image preview"
          class="size-10 shrink-0 rounded-xl object-cover sm:size-11"
        >
        <div class="min-w-0">
          <p class="max-w-32 truncate text-xs font-medium text-[var(--pure-white)] sm:max-w-48">
            {{ selectedFile.name }}
          </p>
          <p class="font-tech text-[10px] text-[var(--light-grey)]">
            {{ formatSize(selectedFile.size) }} · Vision
          </p>
        </div>
        <button
          type="button"
          class="flex size-6 items-center justify-center rounded-full text-[var(--light-grey)] cursor-pointer transition-colors hover:bg-[var(--charcoal-bg)] hover:text-[var(--pure-white)]"
          aria-label="Remove attached image"
          @click="clearFile"
        >
          <UIcon name="i-lucide-x" class="size-3.5" />
        </button>
      </div>

      <!-- Auto-resizing Prompt Textarea -->
      <textarea
        ref="textareaRef"
        v-model="draft"
        rows="1"
        :disabled="sending"
        :placeholder="selectedFile ? 'Ask a question about this image...' : (placeholder || 'Ask anything')"
        class="w-full resize-none bg-transparent px-1 py-1 text-sm leading-relaxed text-[var(--pure-white)] placeholder:text-[var(--light-grey)]/75 focus:outline-none sm:text-base"
        @input="autoResize"
        @keydown="onKeydown"
        @paste="onPaste"
      />

      <!-- Hidden Device File Input -->
      <input
        ref="fileInputRef"
        type="file"
        accept="image/png,image/jpeg,image/gif,image/webp"
        class="hidden"
        @change="onFileChange"
      >

      <!-- Bottom Action Row (ChatGPT-style: + on left, Mic & circular Send on right) -->
      <div class="mt-1.5 flex items-center justify-between gap-2">
        <div class="flex items-center gap-1">
          <UTooltip text="Upload image (PNG, JPEG, GIF, WebP · max 5 MB)">
            <button
              type="button"
              :disabled="sending"
              aria-label="Upload image from device"
              class="flex size-9 items-center justify-center rounded-full text-[var(--light-grey)] cursor-pointer transition-colors hover:bg-[var(--deep-black)]/60 hover:text-[var(--pure-white)] disabled:opacity-50"
              @click="openFilePicker"
            >
              <UIcon name="i-lucide-plus" class="size-5" />
            </button>
          </UTooltip>
        </div>

        <div class="flex items-center gap-1.5">
          <UTooltip :text="listening ? 'Stop voice input' : 'Dictate with voice'">
            <button
              type="button"
              :disabled="sending"
              :aria-label="listening ? 'Stop voice input' : 'Start voice input'"
              class="flex size-9 items-center justify-center rounded-full cursor-pointer transition-all disabled:opacity-50"
              :class="listening
                ? 'bg-red-500/20 text-red-400 ring-1 ring-red-500/50 animate-pulse'
                : 'text-[var(--light-grey)] hover:bg-[var(--deep-black)]/60 hover:text-[var(--pure-white)]'"
              @click="toggleMic"
            >
              <UIcon name="i-lucide-mic" class="size-4.5" />
            </button>
          </UTooltip>

          <button
            type="button"
            :disabled="!canSend"
            aria-label="Send message"
            class="flex size-9 items-center justify-center rounded-full cursor-pointer transition-all disabled:cursor-not-allowed disabled:opacity-35"
            :class="canSend
              ? 'bg-[var(--accent-green)] text-[#0D1400] hover:bg-[#87D100] shadow-[0_0_14px_rgba(118,185,0,0.3)]'
              : 'bg-[var(--cool-grey)]/50 text-[var(--light-grey)]'"
            @click="submit"
          >
            <UIcon
              :name="sending ? 'i-lucide-loader-2' : 'i-lucide-arrow-up'"
              class="size-4.5"
              :class="sending ? 'animate-spin' : ''"
            />
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
