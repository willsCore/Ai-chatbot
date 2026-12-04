<script setup lang="ts">
const { isAuthenticated, signOut } = useAuth()
</script>

<template>
  <div class="min-h-dvh flex flex-col neural-grid-bg text-[var(--pure-white)]">
    <div class="sticky top-0 z-50 px-4 pt-4 sm:px-8 lg:px-14">
      <header class="mx-auto flex h-16 w-full max-w-[1600px] items-center justify-between gap-4 rounded-full px-5 sm:px-8 tech-navbar">
        <!-- Left: Brand Logo -->
        <NuxtLink
          to="/"
          class="inline-flex shrink-0 items-center gap-2.5 cursor-pointer group"
        >
          <span
            class="flex size-9 items-center justify-center rounded-full border border-[var(--accent-green)]/60 bg-[var(--charcoal-bg)] shadow-[0_0_14px_rgba(118,185,0,0.22)] transition-all group-hover:border-[var(--circuit-green)] group-hover:shadow-[0_0_18px_rgba(110,250,95,0.35)]"
          >
            <svg class="size-4.5 text-[var(--accent-green)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <circle cx="12" cy="5" r="2.2" />
              <circle cx="5" cy="18" r="2.2" />
              <circle cx="19" cy="18" r="2.2" />
              <path d="M12 7.2V12m0 0-5.3 4.3M12 12l5.3 4.3" stroke-linecap="round" />
            </svg>
          </span>
          <div class="flex flex-col leading-none">
            <span class="text-sm font-bold tracking-tight text-[var(--pure-white)] sm:text-base">
              SAGE<span class="text-[var(--accent-green)]">.AI</span>
            </span>
            <span class="font-tech text-[9px] tracking-widest text-[var(--light-grey)] uppercase">Neural Core</span>
          </div>
        </NuxtLink>

        <!-- Right: Authenticated Controls + Theme Toggle -->
        <div class="flex shrink-0 items-center gap-2">
          <ClientOnly>
            <template v-if="isAuthenticated">
              <NuxtLink
                to="/chat"
                class="tech-btn-primary inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs sm:text-sm"
              >
                <UIcon name="i-lucide-terminal" class="size-3.5" />
                <span>Workspace</span>
              </NuxtLink>
              <button
                type="button"
                class="tech-btn-secondary inline-flex items-center rounded-full px-3.5 py-1.5 text-xs sm:text-sm"
                @click="signOut"
              >
                Sign out
              </button>
            </template>
          </ClientOnly>

          <UColorModeButton
            color="neutral"
            variant="subtle"
            size="md"
            class="rounded-full cursor-pointer"
          />
        </div>
      </header>
    </div>

    <main class="flex-1 flex flex-col">
      <slot />
    </main>
  </div>
</template>
