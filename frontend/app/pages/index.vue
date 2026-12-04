<script setup lang="ts">
const { isAuthenticated } = useAuth()
</script>

<template>
  <section class="relative flex flex-1 items-center overflow-hidden">
    <!-- Subtle Background Neural Flow Lines -->
    <svg
      class="pointer-events-none absolute inset-0 h-full w-full opacity-25"
      viewBox="0 0 1200 640"
      fill="none"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <path
        d="M40 140 L310 230 L620 140 L920 250 L1180 120"
        stroke="#76B900"
        stroke-width="1"
        class="animate-data-flow"
      />
      <path
        d="M80 510 L380 410 L700 490 L980 370 L1180 480"
        stroke="#00BFFF"
        stroke-width="1"
        class="animate-data-flow"
      />
    </svg>

    <div class="relative mx-auto w-full max-w-[1680px] px-6 py-12 sm:px-10 lg:px-16 xl:px-20">
      <div class="grid grid-cols-1 items-center gap-12 lg:grid-cols-12 lg:gap-16">
        <!-- Left-Aligned Hero Copy -->
        <div class="lg:col-span-7 space-y-7 xl:space-y-8 text-left">
          <div class="inline-flex items-center gap-2.5 rounded-full border border-[var(--cool-grey)] bg-[var(--charcoal-bg)]/90 px-4 py-2 font-tech text-xs xl:text-sm text-[var(--light-grey)]">
            <span class="size-2 rounded-full bg-[var(--circuit-green)] shadow-[0_0_8px_var(--circuit-green)]" />
            <span>NEURAL ENGINE // TEXT · VISION · VOICE</span>
          </div>

          <h1 class="text-4xl font-bold leading-[1.06] tracking-tight text-[var(--pure-white)] sm:text-5xl lg:text-6xl xl:text-7xl">
            Precision AI Intelligence for
            <span class="text-[var(--accent-green)] tech-glow-text">Multimodal</span>
            Workflows
          </h1>

          <p class="max-w-2xl text-base leading-relaxed text-[var(--light-grey)] sm:text-lg xl:text-xl">
            Meet <strong class="text-[var(--pure-white)]">Sage</strong> — a high-speed AI chatbot workspace engineered for real work. Converse with rolling neural context, upload images directly from your device for vision analysis, and dictate prompts by voice.
          </p>

          <div class="flex flex-wrap items-center gap-4 pt-3">
            <ClientOnly>
              <template v-if="isAuthenticated">
                <NuxtLink
                  to="/chat"
                  class="tech-btn-primary inline-flex items-center gap-2.5 rounded-md px-8 py-4 text-sm sm:text-base"
                >
                  <UIcon name="i-lucide-terminal" class="size-4" />
                  <span>Open Chat Workspace</span>
                </NuxtLink>
              </template>
              <template v-else>
                <NuxtLink
                  to="/signup"
                  class="tech-btn-primary inline-flex items-center gap-2.5 rounded-md px-8 py-4 text-sm sm:text-base"
                >
                  <span>Initialize Free Account</span>
                  <UIcon name="i-lucide-arrow-right" class="size-4" />
                </NuxtLink>
                <NuxtLink
                  to="/signin"
                  class="tech-btn-secondary inline-flex items-center gap-2.5 rounded-md px-8 py-4 text-sm sm:text-base"
                >
                  <UIcon name="i-lucide-log-in" class="size-4" />
                  <span>Log in</span>
                </NuxtLink>
              </template>
              <template #fallback>
                <NuxtLink
                  to="/signup"
                  class="tech-btn-primary inline-flex items-center gap-2.5 rounded-md px-8 py-4 text-sm sm:text-base"
                >
                  <span>Initialize Free Account</span>
                  <UIcon name="i-lucide-arrow-right" class="size-4" />
                </NuxtLink>
                <NuxtLink
                  to="/signin"
                  class="tech-btn-secondary inline-flex items-center gap-2.5 rounded-md px-8 py-4 text-sm sm:text-base"
                >
                  <UIcon name="i-lucide-log-in" class="size-4" />
                  <span>Log in</span>
                </NuxtLink>
              </template>
            </ClientOnly>
          </div>
        </div>

        <!-- Right: Pure Abstract Glowing 3D Neural Core Graphic -->
        <div class="lg:col-span-5 flex items-center justify-center lg:justify-end neural-3d-stage">
          <div class="relative flex size-72 items-center justify-center sm:size-96 lg:size-[28rem] xl:size-[34rem]">
            <!-- Ambient Radial Glow -->
            <div
              class="pointer-events-none absolute inset-6 rounded-full opacity-60 blur-3xl"
              style="background: radial-gradient(circle, rgba(118, 185, 0, 0.35) 0%, rgba(0, 191, 255, 0.14) 55%, transparent 75%);"
              aria-hidden="true"
            />

            <svg
              class="relative size-full drop-shadow-[0_0_24px_rgba(118,185,0,0.22)]"
              viewBox="0 0 400 400"
              fill="none"
              aria-hidden="true"
            >
              <defs>
                <radialGradient id="sageCoreGlow" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stop-color="#6EFA5F" stop-opacity="0.9" />
                  <stop offset="40%" stop-color="#76B900" stop-opacity="0.35" />
                  <stop offset="100%" stop-color="#1A1A1A" stop-opacity="0" />
                </radialGradient>
              </defs>

              <!-- Outer Rotating Circuit Ring -->
              <g class="animate-neural-orbit">
                <circle cx="200" cy="200" r="168" stroke="#4A4A4A" stroke-width="1" stroke-dasharray="6 10" />
                <circle cx="200" cy="32" r="5" fill="#76B900" />
                <circle cx="368" cy="200" r="4" fill="#00BFFF" />
                <circle cx="200" cy="368" r="4.5" fill="#6EFA5F" />
                <circle cx="32" cy="200" r="3.5" fill="#76B900" />
              </g>

              <!-- Tilted Elliptical Orbital Rings (3D Depth) -->
              <ellipse cx="200" cy="200" rx="145" ry="62" transform="rotate(-28 200 200)" stroke="#76B900" stroke-opacity="0.45" stroke-width="1.25" class="animate-data-flow" />
              <ellipse cx="200" cy="200" rx="145" ry="62" transform="rotate(32 200 200)" stroke="#00BFFF" stroke-opacity="0.4" stroke-width="1.25" class="animate-data-flow" />

              <!-- Inner Counter-Rotating Ring -->
              <g class="animate-neural-orbit-reverse">
                <circle cx="200" cy="200" r="108" stroke="#76B900" stroke-opacity="0.35" stroke-width="1.2" stroke-dasharray="14 8" />
                <circle cx="294" cy="146" r="4" fill="#6EFA5F" />
                <circle cx="106" cy="254" r="4" fill="#00BFFF" />
              </g>

              <!-- Neural Constellation Mesh -->
              <g stroke="#76B900" stroke-opacity="0.55" stroke-width="1.2">
                <line x1="200" y1="200" x2="200" y2="112" />
                <line x1="200" y1="200" x2="276" y2="156" />
                <line x1="200" y1="200" x2="276" y2="244" />
                <line x1="200" y1="200" x2="200" y2="288" />
                <line x1="200" y1="200" x2="124" y2="244" />
                <line x1="200" y1="200" x2="124" y2="156" />
                <polygon points="200,112 276,156 276,244 200,288 124,244 124,156" stroke="#4A4A4A" stroke-width="1" fill="rgba(42,42,42,0.35)" />
              </g>

              <!-- Center Core Halo & Node -->
              <circle cx="200" cy="200" r="56" fill="url(#sageCoreGlow)" />
              <circle cx="200" cy="200" r="18" fill="#2A2A2A" stroke="#76B900" stroke-width="2" />
              <circle cx="200" cy="200" r="7" fill="#6EFA5F" class="animate-neural-pulse" />

              <!-- Outer Hex Nodes -->
              <circle cx="200" cy="112" r="5" fill="#6EFA5F" class="animate-neural-pulse" />
              <circle cx="276" cy="156" r="4.5" fill="#00BFFF" class="animate-neural-pulse" />
              <circle cx="276" cy="244" r="5" fill="#76B900" class="animate-neural-pulse" />
              <circle cx="200" cy="288" r="4.5" fill="#6EFA5F" class="animate-neural-pulse" />
              <circle cx="124" cy="244" r="4.5" fill="#00BFFF" class="animate-neural-pulse" />
              <circle cx="124" cy="156" r="5" fill="#76B900" class="animate-neural-pulse" />
            </svg>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
