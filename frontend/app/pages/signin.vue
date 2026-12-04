<script setup lang="ts">
definePageMeta({
  middleware: 'guest'
})

const toast = useToast()
const { signIn } = useAuth()

const loading = ref(false)
const showPassword = ref(false)
const state = reactive({
  name: '',
  password: ''
})

async function onSubmit() {
  const name = state.name.trim()
  if (!name || !state.password) {
    toast.add({ title: 'Please enter your username and password', color: 'error' })
    return
  }

  loading.value = true
  try {
    await signIn({ name, password: state.password })
    await navigateTo('/chat')
  } catch (err) {
    toast.add({
      title: extractApiError(err, 'Unable to log in'),
      color: 'error'
    })
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="mx-auto flex flex-1 w-full max-w-[1680px] items-center justify-center px-4 py-6 sm:px-6 sm:py-10">
    <div class="w-full max-w-md lg:max-w-lg rounded-2xl p-5 sm:p-8 lg:p-10 auth-card">
      <div class="mb-5 sm:mb-7 space-y-2">
        <NuxtLink
          to="/"
          class="inline-flex items-center gap-1.5 rounded-md border border-[var(--navbar-border)] bg-[var(--deep-black)]/40 px-3 py-1.5 text-xs font-medium text-[var(--light-grey)] cursor-pointer transition-all hover:border-[var(--accent-green)] hover:text-[var(--circuit-green)]"
        >
          <UIcon name="i-lucide-arrow-left" class="size-3.5" />
          <span>Back to home</span>
        </NuxtLink>

        <h1 class="pt-2 text-xl font-bold tracking-tight text-[var(--pure-white)] sm:text-2xl lg:text-3xl">
          Welcome back
        </h1>
        <p class="text-xs leading-relaxed text-[var(--light-grey)] sm:text-sm">
          Sign in with your username to access your Sage workspace.
        </p>
      </div>

      <UForm :state="state" class="space-y-4 sm:space-y-5" @submit="onSubmit">
        <UFormField label="Username" name="name" required>
          <UInput
            v-model="state.name"
            placeholder="e.g. alex_dev"
            autocomplete="username"
            size="lg"
            class="w-full"
          />
        </UFormField>

        <UFormField label="Password" name="password" required>
          <UInput
            v-model="state.password"
            :type="showPassword ? 'text' : 'password'"
            placeholder="Enter your password"
            autocomplete="current-password"
            size="lg"
            class="w-full"
          >
            <template #trailing>
              <UButton
                :icon="showPassword ? 'i-lucide-eye-off' : 'i-lucide-eye'"
                color="neutral"
                variant="link"
                size="xs"
                :aria-label="showPassword ? 'Hide password' : 'Show password'"
                @click="showPassword = !showPassword"
              />
            </template>
          </UInput>
        </UFormField>

        <button
          type="submit"
          :disabled="loading"
          class="tech-btn-primary mt-2 flex w-full items-center justify-center gap-2 rounded-lg px-4 py-3 text-sm sm:py-3.5 sm:text-base disabled:opacity-60"
        >
          <UIcon v-if="loading" name="i-lucide-loader-2" class="size-4 animate-spin" />
          <span>{{ loading ? 'Authenticating...' : 'Log in to Sage' }}</span>
        </button>
      </UForm>

      <p class="mt-6 sm:mt-7 border-t border-[var(--cool-grey)]/40 pt-5 text-center text-xs sm:text-sm text-[var(--light-grey)]">
        Don't have an account?
        <NuxtLink to="/signup" class="font-medium text-[var(--circuit-green)] hover:underline">
          Create one
        </NuxtLink>
      </p>
    </div>
  </div>
</template>
