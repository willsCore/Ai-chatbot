<script setup lang="ts">
import type { ChatMessage } from '~/types/chat'

const props = defineProps<{
  messages: ChatMessage[]
  loading?: boolean
}>()

const emit = defineEmits<{
  selectMessage: [id: number | string]
  focusComposer: []
}>()

const { signOut } = useAuth()
const search = ref('')

interface TimelineGroup {
  label: string
  items: ChatMessage[]
}

const userPrompts = computed(() => {
  const q = search.value.trim().toLowerCase()
  return props.messages
    .filter(m => m.role === 'user')
    .filter(m => !q || m.content.toLowerCase().includes(q))
    .slice()
    .reverse()
})

const groupedPrompts = computed<TimelineGroup[]>(() => {
  const now = new Date()
  const todayStr = now.toDateString()
  const yesterday = new Date(now)
  yesterday.setDate(now.getDate() - 1)
  const yesterdayStr = yesterday.toDateString()

  const buckets: Record<string, ChatMessage[]> = {
    Today: [],
    Yesterday: [],
    Earlier: []
  }

  for (const msg of userPrompts.value) {
    const d = new Date(msg.created_at)
    const ds = Number.isNaN(d.getTime()) ? '' : d.toDateString()
    if (ds === todayStr) {
      buckets.Today?.push(msg)
    } else if (ds === yesterdayStr) {
      buckets.Yesterday?.push(msg)
    } else {
      buckets.Earlier?.push(msg)
    }
  }

  return Object.entries(buckets)
    .filter(([, items]) => items.length > 0)
    .map(([label, items]) => ({ label, items }))
})

function formatPreview(content: string): string {
  return content.replace(/^\[Image:\s*([^\]]+)\]\n?/, '$1 — ').trim()
}

function isVisionMessage(content: string): boolean {
  return content.startsWith('[Image:')
}

function formatTime(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) {
    return ''
  }
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <UDashboardSidebar
    collapsible
    mode="slideover"
    :default-size="18"
    :min-size="15"
    :max-size="24"
    class="border-r border-[var(--navbar-border)] bg-[var(--navbar-bg)] backdrop-blur-md"
  >
    <template #header="{ collapsed }">
      <div class="flex w-full items-center justify-between gap-2 px-0.5 py-0.5">
        <NuxtLink
          to="/"
          class="inline-flex min-w-0 items-center gap-2.5 cursor-pointer group"
        >
          <span
            class="flex size-8 shrink-0 items-center justify-center rounded-full border border-[var(--accent-green)]/55 bg-[var(--charcoal-bg)] shadow-[0_0_12px_rgba(118,185,0,0.18)] transition-all group-hover:border-[var(--circuit-green)]"
          >
            <svg class="size-4 text-[var(--accent-green)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <circle cx="12" cy="5" r="2.2" />
              <circle cx="5" cy="18" r="2.2" />
              <circle cx="19" cy="18" r="2.2" />
              <path d="M12 7.2V12m0 0-5.3 4.3M12 12l5.3 4.3" stroke-linecap="round" />
            </svg>
          </span>
          <div v-if="!collapsed" class="flex min-w-0 flex-col leading-none">
            <span class="truncate text-sm font-bold tracking-tight text-[var(--pure-white)]">
              SAGE<span class="text-[var(--accent-green)]">.AI</span>
            </span>
            <span class="font-tech text-[9px] uppercase tracking-widest text-[var(--light-grey)]">
              Neural Chat
            </span>
          </div>
        </NuxtLink>

        <UDashboardSidebarCollapse v-if="!collapsed" class="cursor-pointer" />
      </div>
    </template>

    <template #default="{ collapsed }">
      <div v-if="!collapsed" class="flex h-full flex-col gap-4 pt-1">
        <!-- ChatGPT-style Quick Actions -->
        <nav class="space-y-1" aria-label="Workspace navigation">
          <button
            type="button"
            class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-[var(--pure-white)] cursor-pointer transition-colors hover:bg-[var(--charcoal-bg)]/80"
            @click="emit('focusComposer')"
          >
            <UIcon name="i-lucide-square-pen" class="size-4 text-[var(--accent-green)]" />
            <span>New prompt</span>
          </button>

          <NuxtLink
            to="/history"
            class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-[var(--light-grey)] cursor-pointer transition-colors hover:bg-[var(--charcoal-bg)]/80 hover:text-[var(--pure-white)]"
          >
            <UIcon name="i-lucide-history" class="size-4 text-[var(--light-grey)]" />
            <span>History archive</span>
          </NuxtLink>
        </nav>

        <!-- Rounded Search Filter -->
        <div class="relative">
          <UIcon
            name="i-lucide-search"
            class="pointer-events-none absolute top-1/2 left-3 size-3.5 -translate-y-1/2 text-[var(--light-grey)]/75"
          />
          <input
            v-model="search"
            type="search"
            placeholder="Search prompts..."
            aria-label="Search prompts"
            class="w-full rounded-xl border border-[var(--navbar-border)] bg-[var(--deep-black)]/70 py-2 pr-3 pl-8.5 text-xs text-[var(--pure-white)] placeholder:text-[var(--light-grey)]/70 focus:border-[var(--accent-green)]/70 focus:outline-none transition-colors"
          >
        </div>

        <!-- Loading Skeleton -->
        <div v-if="loading" class="space-y-2 py-1" aria-busy="true">
          <div
            v-for="n in 4"
            :key="n"
            class="h-10 animate-pulse rounded-xl bg-[var(--charcoal-bg)]/60"
          />
        </div>

        <!-- Empty State -->
        <div
          v-else-if="!groupedPrompts.length"
          class="rounded-xl border border-dashed border-[var(--navbar-border)] px-3 py-5 text-center text-xs text-[var(--light-grey)]/80"
        >
          {{ search ? 'No matching prompts found.' : 'Your recent prompts will appear here.' }}
        </div>

        <!-- Grouped Timeline -->
        <div v-else class="flex-1 space-y-5 overflow-y-auto pr-0.5">
          <div v-for="group in groupedPrompts" :key="group.label" class="space-y-1.5">
            <div class="flex items-center justify-between px-2.5">
              <span class="font-tech text-[10px] font-semibold uppercase tracking-widest text-[var(--light-grey)]/75">
                {{ group.label }}
              </span>
              <span class="font-tech text-[10px] text-[var(--light-grey)]/55">
                {{ group.items.length }}
              </span>
            </div>

            <button
              v-for="item in group.items"
              :key="item.id"
              type="button"
              class="group flex w-full items-center gap-2.5 rounded-xl border-l-2 border-transparent px-2.5 py-2 text-left cursor-pointer transition-all hover:border-[var(--accent-green)] hover:bg-[var(--charcoal-bg)]/80"
              @click="emit('selectMessage', item.id)"
            >
              <UIcon
                :name="isVisionMessage(item.content) ? 'i-lucide-image' : 'i-lucide-message-square'"
                class="size-3.5 shrink-0"
                :class="isVisionMessage(item.content) ? 'text-[var(--electric-blue)]' : 'text-[var(--accent-green)]'"
              />
              <span class="min-w-0 flex-1 truncate text-[13px] text-[var(--pure-white)]/90 group-hover:text-[var(--pure-white)]">
                {{ formatPreview(item.content) }}
              </span>
              <span class="shrink-0 font-tech text-[10px] text-[var(--light-grey)]/60">
                {{ formatTime(item.created_at) }}
              </span>
            </button>
          </div>
        </div>
      </div>

      <!-- Collapsed Icon Rail -->
      <div v-else class="flex flex-col items-center gap-2 pt-2">
        <UDashboardSidebarCollapse class="cursor-pointer" />
        <UButton
          icon="i-lucide-square-pen"
          color="neutral"
          variant="ghost"
          size="sm"
          aria-label="New prompt"
          class="cursor-pointer"
          @click="emit('focusComposer')"
        />
        <UButton
          to="/history"
          icon="i-lucide-history"
          color="neutral"
          variant="ghost"
          size="sm"
          aria-label="History archive"
          class="cursor-pointer"
        />
      </div>
    </template>

    <template #footer="{ collapsed }">
      <div
        v-if="!collapsed"
        class="w-full border-t border-[var(--navbar-border)] pt-3"
      >
        <button
          type="button"
          class="flex w-full items-center justify-center gap-2 rounded-xl border border-[var(--navbar-border)] bg-[var(--deep-black)]/55 px-3 py-2 text-xs font-medium text-[var(--light-grey)] cursor-pointer transition-all hover:border-[var(--accent-green)]/60 hover:text-[var(--pure-white)]"
          @click="signOut"
        >
          <UIcon name="i-lucide-log-out" class="size-3.5" />
          <span>Sign out</span>
        </button>
      </div>

      <div v-else class="flex flex-col items-center border-t border-[var(--navbar-border)] pt-3">
        <UButton
          icon="i-lucide-log-out"
          color="neutral"
          variant="ghost"
          size="sm"
          aria-label="Sign out"
          class="cursor-pointer"
          @click="signOut"
        />
      </div>
    </template>
  </UDashboardSidebar>
</template>
