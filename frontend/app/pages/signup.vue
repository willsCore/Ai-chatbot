<script setup lang="ts">
definePageMeta({
  middleware: 'guest'
})

const EMAIL_REGEX = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

const toast = useToast()
const { signUp } = useAuth()

const loading = ref(false)
const showPassword = ref(false)
const state = reactive({
  name: '',
  email: '',
  password: '',
  confirm_password: ''
})

async function onSubmit() {
  const name = state.name.trim()
  const email = state.email.trim()

  if (!name) {
    toast.add({ title: 'Username is required', color: 'error' })
    return
  }
  if (name.length > 50) {
    toast.add({ title: 'Username must be at most 50 characters', color: 'error' })
    return
  }
  if (!EMAIL_REGEX.test(email)) {
    toast.add({ title: 'Please enter a valid email address', color: 'error' })
    return
  }
  if (!state.password.trim() || state.password.length < 8) {
    toast.add({ title: 'Password must be at least 8 characters', color: 'error' })
    return
  }
  if (state.password.length > 128) {
    toast.add({ title: 'Password must be at most 128 characters', color: 'error' })
    return
  }
  if (state.password !== state.confirm_password) {
    toast.add({ title: 'Passwords do not match', color: 'error' })
    return
  }

  loading.value = true
  try {
    await signUp({
      name,
      email,
      password: state.password,
      confirm_password: state.confirm_password
    })
    toast.add({
      title: 'Account created',
      description: 'You can now log in to start chatting with Sage.',
      color: 'success'
    })
    await navigateTo('/signin')
  } catch (err) {
    toast.add({
      title: extractApiError(err, 'Unable to create account'),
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
          Create your account
        </h1>
        <p class="text-xs leading-relaxed text-[var(--light-grey)] sm:text-sm">
          Sign up with your email to start chatting with Sage.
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

        <UFormField label="Email" name="email" required>
          <UInput
            v-model="state.email"
            type="email"
            placeholder="you@example.com"
            autocomplete="email"
            size="lg"
            class="w-full"
          />
        </UFormField>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <UFormField label="Password" name="password" required>
            <UInput
              v-model="state.password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Create a password"
              autocomplete="new-password"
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

          <UFormField label="Confirm Password" name="confirm_password" required>
            <UInput
              v-model="state.confirm_password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Re-enter password"
              autocomplete="new-password"
              size="lg"
              class="w-full"
            />
          </UFormField>
        </div>

        <button
          type="submit"
          :disabled="loading"
          class="tech-btn-primary mt-2 flex w-full items-center justify-center gap-2 rounded-lg px-4 py-3 text-sm sm:py-3.5 sm:text-base disabled:opacity-60"
        >
          <UIcon v-if="loading" name="i-lucide-loader-2" class="size-4 animate-spin" />
          <span>{{ loading ? 'Creating Account...' : 'Create Account' }}</span>
        </button>
      </UForm>

      <p class="mt-6 sm:mt-7 border-t border-[var(--cool-grey)]/40 pt-5 text-center text-xs sm:text-sm text-[var(--light-grey)]">
        Already have an account?
        <NuxtLink to="/signin" class="font-medium text-[var(--circuit-green)] hover:underline">
          Log in
        </NuxtLink>
      </p>
    </div>
  </div>
</template>
