<script setup lang="ts">
import type { MfaChallenge } from '~/composables/useMfa'
import { errorDetail } from '~/utils/error'

definePageMeta({
  layout: 'guest'
})

const { t } = useI18n()
const auth = useAuth()
const toast = useToast()

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

const isLoading = ref(false)
const challenge = ref<MfaChallenge>()
const formState = reactive({
  email: '',
  password: ''
})
const errorMessage = ref('')
const emailError = ref('')
const passwordError = ref('')
const forgotOpen = ref(false)
const resetLink = ref('')
const resetError = ref('')

function openForgot() {
  resetLink.value = ''
  resetError.value = ''
  forgotOpen.value = true
}

async function followResetLink() {
  resetError.value = ''
  try {
    const url = new URL(resetLink.value.trim(), window.location.origin)
    const token = url.searchParams.get('token')
    if (url.origin !== window.location.origin || url.pathname !== '/set-password' || !token) {
      throw new Error('Invalid local link')
    }
    resetLink.value = ''
    forgotOpen.value = false
    await navigateTo({ path: '/set-password', query: { token } })
  } catch {
    resetError.value = 'Enter a valid password reset link from this clinic application.'
  }
}

function validate(): boolean {
  emailError.value = ''
  passwordError.value = ''

  const email = formState.email.trim()
  if (!email) {
    emailError.value = t('auth.emailRequired')
  } else if (!EMAIL_RE.test(email)) {
    emailError.value = t('auth.emailInvalid')
  }

  if (!formState.password) {
    passwordError.value = t('auth.passwordRequired')
  }

  return !emailError.value && !passwordError.value
}

function mapError(err: unknown): string {
  const e = err as {
    statusCode?: number
    status?: number
    message?: string
    data?: { message?: string }
  }
  const status = e.statusCode ?? e.status
  if (errorDetail(err) === 'mfa_unavailable') return t('mfa.unavailable')

  switch (status) {
    case 400:
    case 401:
      return t('auth.invalidCredentials')
    case 403:
      return t('auth.accountInactive')
    case 422:
      return t('auth.invalidCredentials')
    case 429:
      return t('auth.tooManyAttempts')
  }

  if (!status || status === 0 || (e.message && /network|fetch|failed/i.test(e.message))) {
    return t('auth.networkError')
  }
  if (status >= 500) {
    return t('auth.serverError')
  }
  return t('auth.unknownError')
}

async function onSubmit() {
  errorMessage.value = ''
  if (!validate()) return

  isLoading.value = true
  try {
    const pending = await auth.login({
      email: formState.email.trim(),
      password: formState.password
    })

    formState.password = ''
    if (pending) {
      challenge.value = pending
      return
    }
    await entered()
  } catch (error: unknown) {
    errorMessage.value = mapError(error)
  } finally {
    isLoading.value = false
  }
}

async function entered() {
  toast.add({ title: t('auth.loginSuccess'), color: 'success' })
  await navigateTo('/')
}

async function verified() {
  await auth.fetchUser()
  await entered()
}

watch(() => formState.email, () => {
  if (emailError.value) emailError.value = ''
  if (errorMessage.value) errorMessage.value = ''
})
watch(() => formState.password, () => {
  if (passwordError.value) passwordError.value = ''
  if (errorMessage.value) errorMessage.value = ''
})
</script>

<template>
  <div class="w-full max-w-[400px] p-6">
    <!-- Brand -->
    <div class="text-center mb-6">
      <img
        src="/logo-icon.svg"
        alt="DentalPin"
        width="56"
        height="56"
        class="mx-auto mb-3"
      >
      <h1 class="text-h1 text-default">
        DentalPin
      </h1>
      <p class="text-caption text-muted mt-1">
        {{ t('app.tagline') }}
      </p>
    </div>

    <UCard>
      <MfaChallengeForm
        v-if="challenge"
        :challenge="challenge"
        @verified="verified"
        @cancel="challenge = undefined"
      />
      <form
        v-else
        method="post"
        class="space-y-4"
        @submit.prevent="onSubmit"
      >
        <!-- Error message — pastel danger (DESIGN §2.4) -->
        <div
          v-if="errorMessage"
          class="alert-surface-danger rounded-token-md px-3 py-2 flex items-start gap-2"
          role="alert"
        >
          <UIcon
            name="i-lucide-alert-circle"
            class="w-4 h-4 mt-0.5 shrink-0"
            :style="{ color: 'var(--color-danger-accent)' }"
          />
          <span class="text-body">
            {{ errorMessage }}
          </span>
        </div>

        <UFormField
          :label="t('auth.email')"
          name="email"
          :error="emailError || undefined"
        >
          <UInput
            v-model="formState.email"
            type="email"
            class="w-full"
            :placeholder="t('auth.email')"
            icon="i-lucide-mail"
            autocomplete="email"
            :disabled="isLoading"
          />
        </UFormField>

        <UFormField
          :label="t('auth.password')"
          name="password"
          :error="passwordError || undefined"
        >
          <UInput
            v-model="formState.password"
            type="password"
            class="w-full"
            :placeholder="t('auth.password')"
            icon="i-lucide-lock"
            autocomplete="current-password"
            :disabled="isLoading"
          />
        </UFormField>

        <UButton
          type="submit"
          color="primary"
          variant="soft"
          block
          :loading="isLoading"
          :disabled="isLoading"
        >
          {{ t('auth.loginButton') }}
        </UButton>
        <UButton type="button" variant="link" block @click="openForgot">
          Forgot password?
        </UButton>
      </form>
    </UCard>

    <UModal v-model:open="forgotOpen" title="Forgot password?">
      <template #body>
        <form method="post" class="space-y-4" @submit.prevent="followResetLink">
          <p class="text-sm text-muted">
            Ask an authorized clinic administrator to generate a password reset link in Settings → People → Clinic Users.
            This local application does not send an automatic email or OTP.
          </p>
          <p class="text-sm text-muted">
            Open the link on this computer while Dental Desk is running, or paste it below. Treat the link as a password.
          </p>
          <UFormField label="Password reset link" :error="resetError || undefined">
            <UInput v-model="resetLink" type="password" autocomplete="off" class="w-full" required />
          </UFormField>
          <div class="flex justify-end gap-2">
            <UButton type="button" variant="ghost" @click="forgotOpen = false; resetLink = ''">Cancel</UButton>
            <UButton type="submit" :disabled="!resetLink.trim()">Open reset link</UButton>
          </div>
        </form>
      </template>
    </UModal>

    <DemoCredentialsHint />

    <p class="text-center text-caption text-subtle mt-6">
      &copy; {{ new Date().getFullYear() }} DentalPin
    </p>
  </div>
</template>
