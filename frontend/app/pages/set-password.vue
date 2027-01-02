<script setup lang="ts">
import { isStrongPassword } from '~/utils/passwordPolicy'
import type { MfaChallenge } from '~/composables/useMfa'
import type { AuthTokens } from '~/types'

/**
 * Invite landing: consume the one-time token from the URL, set a password
 * and sign in. Public route (guest layout).
 */
definePageMeta({
  layout: 'guest'
})

const { t } = useI18n()
const route = useRoute()
const api = useApi()
const auth = useAuth()
const toast = useToast()

const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))
const password = ref('')
const passwordConfirm = ref('')
const errors = reactive<Record<string, string>>({})
const errorMessage = ref('')
const isLoading = ref(false)
const challenge = ref<MfaChallenge>()
const linkStatus = ref<'checking' | 'valid' | 'invalid' | 'unavailable'>('checking')
let checkVersion = 0

function clearPasswords() {
  password.value = ''
  passwordConfirm.value = ''
  errors.password = ''
  errors.passwordConfirm = ''
  errorMessage.value = ''
}

async function checkLink() {
  const version = ++checkVersion
  linkStatus.value = 'checking'
  if (!token.value) {
    linkStatus.value = 'invalid'
    return
  }
  try {
    await api.post('/api/v1/auth/set-password/validate', { token: token.value }, {
      skipAuth: true, errorToast: false
    })
    if (version === checkVersion) linkStatus.value = 'valid'
  } catch (cause) {
    if (version !== checkVersion) return
    const status = (cause as { statusCode?: number }).statusCode
    linkStatus.value = status === 400 ? 'invalid' : 'unavailable'
    if (linkStatus.value === 'invalid') clearPasswords()
  }
}

function recheckRestoredPage(event: PageTransitionEvent) {
  if (event.persisted && !challenge.value && !isLoading.value) void checkLink()
}

onMounted(() => {
  void checkLink()
  window.addEventListener('pageshow', recheckRestoredPage)
})
onBeforeUnmount(() => {
  checkVersion++
  window.removeEventListener('pageshow', recheckRestoredPage)
})
watch(token, () => {
  challenge.value = undefined
  clearPasswords()
  void checkLink()
})

function validate(): boolean {
  if (!password.value) errors.password = t('setup.passwordRequired')
  else if (Array.from(password.value).length < 8) errors.password = t('setup.passwordTooShort')
  else if (!isStrongPassword(password.value)) errors.password = t('setup.passwordWeak')
  else errors.password = ''
  errors.passwordConfirm = password.value === passwordConfirm.value ? '' : t('setup.passwordMismatch')
  return !errors.password && !errors.passwordConfirm
}

async function onSubmit() {
  errorMessage.value = ''
  if (isLoading.value || linkStatus.value !== 'valid' || !validate()) return
  isLoading.value = true
  try {
    const res = await api.post<AuthTokens | MfaChallenge>(
      '/api/v1/auth/set-password',
      { token: token.value, password: password.value },
      // The catch renders errorMessage inline on the form.
      { skipAuth: true, errorToast: false }
    )
    clearPasswords()
    linkStatus.value = 'invalid'
    if ('mfa_required' in res) {
      challenge.value = res
      return
    }
    await verified()
  } catch (error: unknown) {
    const status = (error as { statusCode?: number }).statusCode
    if (status === 400) {
      clearPasswords()
      linkStatus.value = 'invalid'
    } else {
      errorMessage.value = t('setup.error')
    }
  } finally {
    isLoading.value = false
  }
}
async function verified() {
  await auth.applyTokens()
  toast.add({ title: t('setup.success'), color: 'success' })
  await navigateTo('/', { replace: true })
}
</script>

<template>
  <div class="w-full max-w-[440px] p-4 sm:p-6">
    <div class="text-center mb-6">
      <img
        src="/logo-icon.svg"
        alt="Dental Desk"
        width="56"
        height="56"
        class="mx-auto mb-3"
      >
      <h1 class="text-h1 text-default">
        {{ t('settings.invite.setPasswordTitle') }}
      </h1>
      <p class="text-caption text-muted mt-1">
        {{ t('settings.invite.setPasswordSubtitle') }}
      </p>
    </div>

    <UCard>
      <MfaChallengeForm
        v-if="challenge"
        :challenge="challenge"
        @verified="verified"
        @cancel="navigateTo('/login')"
      />
      <div v-else-if="linkStatus === 'checking'" role="status" class="text-sm text-muted">
        Checking password reset link…
      </div>
      <div v-else-if="linkStatus === 'invalid'" class="space-y-4">
        <p role="alert" class="alert-surface-danger rounded-token-md px-3 py-2 text-body">
          This password reset link has already been used, expired, or is invalid.
          Ask your clinic administrator for a new link.
        </p>
        <UButton to="/login" block>Back to sign in</UButton>
      </div>
      <div v-else-if="linkStatus === 'unavailable'" class="space-y-4">
        <p role="alert" class="text-sm text-error">
          Unable to verify the password reset link. Check that Dental Desk is running and try again.
        </p>
        <UButton type="button" block @click="checkLink">Retry</UButton>
      </div>

      <form
        v-else
        method="post"
        class="space-y-4"
        @submit.prevent="onSubmit"
      >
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
          <span class="text-body">{{ errorMessage }}</span>
        </div>

        <UFormField
          :label="t('setup.password')"
          name="password"
          :error="errors.password || undefined"
        >
          <PasswordInput
            v-model="password"
            class="w-full"
            icon="i-lucide-lock"
            autocomplete="new-password"
            :disabled="isLoading"
          />
          <PasswordRequirements :password="password" />
        </UFormField>

        <UFormField
          :label="t('setup.passwordConfirm')"
          name="passwordConfirm"
          :error="errors.passwordConfirm || undefined"
        >
          <PasswordInput
            v-model="passwordConfirm"
            class="w-full"
            icon="i-lucide-lock"
            autocomplete="new-password"
            :disabled="isLoading"
          />
        </UFormField>

        <UButton
          type="submit"
          color="primary"
          block
          :loading="isLoading"
          :disabled="isLoading"
        >
          {{ t('settings.invite.setPasswordSubmit') }}
        </UButton>
      </form>
    </UCard>
  </div>
</template>
