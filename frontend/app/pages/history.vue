<script setup lang="ts">
import type { ChatMessage } from '~/types/chat'

definePageMeta({
  layout: 'workspace',
  middleware: 'auth'
})

const { messages, loadingHistory, loadHistory } = useChat()

const query = ref('')
const filterMode = ref<'all' | 'text' | 'vision'>('all')
const newestFirst = ref(false)

interface DateSection {
  label: string
  items: ChatMessage[]
}

const filteredMessages = computed(() => {
  const q = query.value.trim().toLowerCase()
  const list = messages.value.filter((msg) => {
    const isVision = msg.content.startsWith('[Image:')
    if (filterMode.value === 'vision' && !isVision) {
      return false
    }
    if (filterMode.value === 'text' && isVision) {
      return false
    }
    if (q && !msg.content.toLowerCase().includes(q)) {
      return false
    }
    return true
  })
  return newestFirst.value ? list.slice().reverse() : list
})

const groupedSections = computed<DateSection[]>(() => {
  const now = new Date()
  const todayStr = now.toDateString()
  const yesterday = new Date(now)
  yesterday.setDate(now.getDate() - 1)
  const yesterdayStr = yesterday.toDateString()

  const map = new Map<string, ChatMessage[]>()
  for (const msg of filteredMessages.value) {
    const d = new Date(msg.created_at)
    let label = 'Earlier'
    if (!Number.isNaN(d.getTime())) {
      const ds = d.toDateString()
      if (ds === todayStr) {
        label = 'Today'
      } else if (ds === yesterdayStr) {
        label = 'Yesterday'
      } else {
        label = d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
      }
    }
    const bucket = map.get(label)
    if (bucket) {
      bucket.push(msg)
    } else {
      map.set(label, [msg])
    }
  }

  return Array.from(map.entries()).map(([label, items]) => ({ label, items }))
})

function jumpToMessage(id: number | string) {
  if (!import.meta.client) {
    return
  }
  const el = document.getElementById(`msg-${id}`)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }
}

function goToChat() {
  navigateTo('/chat')
}

onMounted(async () => {
  await loadHistory()
})
</script>

<template>
  <ChatSidebar
    :messages="messages"
    :loading="loadingHistory"
    @select-message="jumpToMessage"
    @focus-composer="goToChat"
  />

  <UDashboardPanel class="neural-grid-bg">
    <template #header>
      <div class="flex h-14 items-center justify-between px-3 sm:px-6">
        <div class="flex items-center gap-2">
          <UDashboardSidebarToggle class="cursor-pointer lg:hidden" />
          <h1 class="text-sm font-semibold tracking-tight text-[var(--pure-white)] sm:text-base">
            History Archive
          </h1>
        </div>

        <div class="flex items-center gap-2">
          <NuxtLink
            to="/chat"
            class="tech-btn-primary inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs sm:text-sm"
          >
            <UIcon name="i-lucide-message-square" class="size-3.5" />
            <span>Back to Chat</span>
          </NuxtLink>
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
      <div class="flex h-full min-h-0 flex-col">
        <!-- Frosted Filter Toolbar -->
        <div class="px-3 pt-2 pb-3 sm:px-6">
          <div class="mx-auto flex w-full max-w-3xl flex-col gap-3 rounded-2xl border border-[var(--navbar-border)] bg-[var(--navbar-bg)] p-3 backdrop-blur-md sm:flex-row sm:items-center sm:justify-between">
            <div class="relative flex-1">
              <UIcon
                name="i-lucide-search"
                class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-[var(--light-grey)]/75"
              />
              <input
                v-model="query"
                type="search"
                placeholder="Search full conversation history..."
                aria-label="Search full conversation history"
                class="w-full rounded-xl border border-[var(--navbar-border)] bg-[var(--deep-black)]/70 py-2 pr-3 pl-9 text-xs text-[var(--pure-white)] placeholder:text-[var(--light-grey)]/70 focus:border-[var(--accent-green)]/70 focus:outline-none sm:text-sm"
              >
            </div>

            <div class="flex flex-wrap items-center justify-between gap-2 sm:justify-end">
              <div class="inline-flex rounded-xl border border-[var(--navbar-border)] bg-[var(--deep-black)]/60 p-0.5">
                <button
                  v-for="mode in (['all', 'text', 'vision'] as const)"
                  :key="mode"
                  type="button"
                  class="rounded-lg px-2.5 py-1 text-xs font-medium capitalize cursor-pointer transition-colors"
                  :class="filterMode === mode
                    ? 'bg-[var(--accent-green)] text-[#0D1400]'
                    : 'text-[var(--light-grey)] hover:text-[var(--pure-white)]'"
                  @click="filterMode = mode"
                >
                  {{ mode }}
                </button>
              </div>

              <button
                type="button"
                class="inline-flex items-center gap-1 rounded-xl border border-[var(--navbar-border)] bg-[var(--deep-black)]/60 px-2.5 py-1.5 font-tech text-[11px] text-[var(--light-grey)] cursor-pointer transition-colors hover:border-[var(--accent-green)]/60 hover:text-[var(--pure-white)]"
                @click="newestFirst = !newestFirst"
              >
                <UIcon :name="newestFirst ? 'i-lucide-arrow-down-wide-narrow' : 'i-lucide-arrow-up-narrow-wide'" class="size-3.5" />
                <span>{{ newestFirst ? 'Newest' : 'Oldest' }}</span>
              </button>

              <span class="font-tech text-[11px] text-[var(--light-grey)]/80">
                {{ filteredMessages.length }}/{{ messages.length }}
              </span>
            </div>
          </div>
        </div>

        <!-- Scrollable Archive Stream -->
        <div class="flex-1 overflow-y-auto px-3 pt-2 pb-8 sm:px-6">
          <div class="mx-auto flex w-full max-w-3xl flex-col gap-7">
            <div v-if="loadingHistory" class="space-y-4 py-6" aria-busy="true">
              <div class="ml-auto h-10 w-1/3 animate-pulse rounded-3xl bg-[var(--charcoal-bg)]" />
              <div class="h-16 w-3/4 animate-pulse rounded-2xl bg-[var(--charcoal-bg)]/60" />
              <div class="ml-auto h-10 w-2/5 animate-pulse rounded-3xl bg-[var(--charcoal-bg)]" />
            </div>

            <div
              v-else-if="!groupedSections.length"
              class="mx-auto flex max-w-md flex-col items-center justify-center rounded-2xl border border-dashed border-[var(--navbar-border)] bg-[var(--navbar-bg)] px-6 py-12 text-center backdrop-blur-md"
            >
              <UIcon name="i-lucide-history" class="mb-3 size-8 text-[var(--light-grey)]/70" />
              <p class="text-sm font-medium text-[var(--pure-white)]">
                {{ query || filterMode !== 'all' ? 'No matching messages' : 'No saved messages yet' }}
              </p>
              <p class="mt-1 text-xs text-[var(--light-grey)]">
                {{ query || filterMode !== 'all' ? 'Try clearing your search or switching filters.' : 'Start a conversation with Sage to build your history.' }}
              </p>
              <NuxtLink
                v-if="!messages.length"
                to="/chat"
                class="tech-btn-primary mt-4 inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs"
              >
                <span>Start chatting</span>
              </NuxtLink>
            </div>

            <template v-else>
              <section
                v-for="section in groupedSections"
                :key="section.label"
                class="space-y-5"
              >
                <div class="flex items-center gap-3">
                  <div class="h-px flex-1 bg-[var(--navbar-border)]/70" />
                  <span class="font-tech text-[11px] uppercase tracking-widest text-[var(--light-grey)]/80">
                    {{ section.label }}
                  </span>
                  <div class="h-px flex-1 bg-[var(--navbar-border)]/70" />
                </div>

                <div class="flex flex-col gap-5 sm:gap-7">
                  <ChatMessageBubble
                    v-for="msg in section.items"
                    :key="msg.id"
                    :message="msg"
                  />
                </div>
              </section>
            </template>
          </div>
        </div>
      </div>
    </template>
  </UDashboardPanel>
</template>
