<script setup lang="ts">
definePageMeta({
  layout: 'workspace',
  middleware: 'auth'
})

const { messages, loadingHistory, sending, loadHistory, sendText, sendVision } = useChat()

const scrollContainer = ref<HTMLElement | null>(null)
const composerRef = ref<{ focus: () => void } | null>(null)

const starterPills = [
  { icon: 'i-lucide-code-2', label: 'Write Python code', prompt: 'Help me write a clean Python function to parse a CSV file.' },
  { icon: 'i-lucide-lightbulb', label: 'Explain a concept', prompt: 'Explain how JWT authentication works in 4 concise bullet points.' },
  { icon: 'i-lucide-sparkles', label: 'Brainstorm ideas', prompt: 'Brainstorm 3 practical project ideas using Flask and MySQL.' },
  { icon: 'i-lucide-file-text', label: 'Summarize topic', prompt: 'Summarize the key differences between REST and WebSockets.' }
]

const hasMessages = computed(() => messages.value.length > 0 || sending.value)

function scrollToBottom(smooth = true) {
  nextTick(() => {
    if (!scrollContainer.value) {
      return
    }
    scrollContainer.value.scrollTo({
      top: scrollContainer.value.scrollHeight,
      behavior: smooth ? 'smooth' : 'auto'
    })
  })
}

function jumpToMessage(id: number | string) {
  if (!import.meta.client) {
    return
  }
  const el = document.getElementById(`msg-${id}`)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }
}

function focusComposer() {
  scrollToBottom()
  nextTick(() => {
    composerRef.value?.focus()
  })
}

async function handleSendText(text: string) {
  scrollToBottom()
  await sendText(text)
  scrollToBottom()
}

async function handleSendVision(file: File, question: string) {
  scrollToBottom()
  await sendVision(file, question)
  scrollToBottom()
}

onMounted(async () => {
  await loadHistory()
  scrollToBottom(false)
})

watch(() => messages.value.length, () => {
  scrollToBottom()
})
</script>

<template>
  <ChatSidebar
    :messages="messages"
    :loading="loadingHistory"
    @select-message="jumpToMessage"
    @focus-composer="focusComposer"
  />

  <UDashboardPanel class="neural-grid-bg">
    <!-- Minimal Borderless Top Bar (mobile drawer toggle + brand on <lg, no duplicate on desktop) -->
    <template #header>
      <div class="flex h-14 items-center justify-between px-3 sm:px-6">
        <div class="flex items-center gap-2">
          <UDashboardSidebarToggle class="cursor-pointer lg:hidden" />
          <span class="text-sm font-bold tracking-tight text-[var(--pure-white)] lg:hidden">
            SAGE<span class="text-[var(--accent-green)]">.AI</span>
          </span>
        </div>

        <div class="flex items-center gap-1.5">
          <UButton
            v-if="hasMessages"
            icon="i-lucide-arrow-down"
            color="neutral"
            variant="ghost"
            size="sm"
            aria-label="Scroll to latest message"
            class="cursor-pointer"
            @click="scrollToBottom()"
          />
          <UColorModeButton
            color="neutral"
            variant="ghost"
            size="sm"
            class="cursor-pointer"
          />
        </div>
      </div>
    </template>

    <template #body>
      <!-- Loading Skeleton -->
      <div v-if="loadingHistory" class="flex h-full items-center justify-center px-3 sm:px-6">
        <div class="w-full max-w-3xl space-y-4" aria-busy="true">
          <div class="ml-auto h-10 w-1/3 animate-pulse rounded-3xl bg-[var(--charcoal-bg)]" />
          <div class="h-16 w-3/4 animate-pulse rounded-2xl bg-[var(--charcoal-bg)]/60" />
          <div class="ml-auto h-10 w-2/5 animate-pulse rounded-3xl bg-[var(--charcoal-bg)]" />
        </div>
      </div>

      <!-- ChatGPT Empty State: Greeting + Composer + Starter Pills centered in viewport -->
      <div
        v-else-if="!hasMessages"
        class="flex h-full flex-col items-center justify-center px-3 pb-12 sm:px-6 sm:pb-16"
      >
        <h1 class="mb-6 text-center text-2xl font-semibold tracking-tight text-[var(--pure-white)] sm:mb-7 sm:text-3xl">
          What can I help with?
        </h1>

        <ChatComposer
          ref="composerRef"
          :sending="sending"
          placeholder="Ask anything, or drop an image..."
          @send-text="handleSendText"
          @send-vision="handleSendVision"
        />

        <div class="mt-4 flex max-w-2xl flex-wrap items-center justify-center gap-2 sm:mt-5">
          <button
            v-for="pill in starterPills"
            :key="pill.label"
            type="button"
            class="inline-flex min-h-9 items-center gap-1.5 rounded-full border border-[var(--navbar-border)] bg-[var(--navbar-bg)] backdrop-blur-md px-3.5 py-2 text-xs font-medium text-[var(--light-grey)] cursor-pointer transition-all hover:border-[var(--accent-green)]/60 hover:text-[var(--pure-white)]"
            @click="handleSendText(pill.prompt)"
          >
            <UIcon :name="pill.icon" class="size-3.5 text-[var(--accent-green)]" />
            <span>{{ pill.label }}</span>
          </button>
        </div>
      </div>

      <!-- Active Chat State: Scrollable stream + Floating bottom pill composer -->
      <div v-else class="flex h-full min-h-0 flex-col">
        <div
          ref="scrollContainer"
          class="flex-1 overflow-y-auto px-3 pt-3 pb-5 sm:px-6 sm:pt-4 sm:pb-6"
        >
          <div class="mx-auto flex w-full max-w-3xl flex-col gap-5 sm:gap-7">
            <ChatMessageBubble
              v-for="msg in messages"
              :key="msg.id"
              :message="msg"
            />

            <div v-if="sending" class="flex items-center gap-3">
              <div
                class="flex size-7 shrink-0 items-center justify-center rounded-full border border-[var(--accent-green)]/45 bg-[var(--charcoal-bg)] text-[var(--accent-green)]"
                aria-hidden="true"
              >
                <UIcon name="i-lucide-loader-2" class="size-3.5 animate-spin" />
              </div>
              <UChatShimmer text="Sage is thinking..." class="text-sm text-[var(--light-grey)]" />
            </div>
          </div>
        </div>

        <div class="px-3 pt-2 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:px-6 sm:pb-6">
          <ChatComposer
            ref="composerRef"
            :sending="sending"
            placeholder="Message Sage..."
            @send-text="handleSendText"
            @send-vision="handleSendVision"
          />
        </div>
      </div>
    </template>
  </UDashboardPanel>
</template>
