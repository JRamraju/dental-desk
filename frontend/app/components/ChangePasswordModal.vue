<script setup lang="ts">
import { isStrongPassword } from '~/utils/passwordPolicy'
import { errorDetail } from '~/utils/error'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'update:open', value: boolean): void }>()
const api = useApi()
const auth = useAuth()
const toast = useToast()
const currentPassword = ref('')
const newPassword = ref('')
const confirmation = ref('')
const busy = ref(false)
const error = ref('')
const canSubmit = computed(() => !!currentPassword.value && isStrongPassword(newPassword.value)
  && newPassword.value !== currentPassword.value && newPassword.value === confirmation.value)
const open = computed({
  get: () => props.open,
  set: (value: boolean) => { if (!busy.value) emit('update:open', value) }
})
function clear() {
  currentPassword.value = ''
  newPassword.value = ''
  confirmation.value = ''
  error.value = ''
}
watch(() => props.open, () => clear())
async function submit() {
  if (busy.value || !canSubmit.value) return
  error.value = ''
  busy.value = true
  try {
    await api.post('/api/v1/auth/change-password', {
      current_password: currentPassword.value,
      new_password: newPassword.value
    }, { errorToast: false })
    clear()
    emit('update:open', false)
    toast.add({ title: 'Password changed. Sign in with your new password.', color: 'success' })
    await auth.logout()
  } catch (cause) {
    error.value = errorDetail(cause) ?? 'Unable to change password. Check your connection and try again.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UModal v-model:open="open" title="Change password" :dismissible="!busy">
    <template #body>
      <form id="staff-change-password" method="post" class="space-y-4" @submit.prevent="submit">
        <p class="text-sm text-muted">Changing your password signs you out on all devices.</p>
        <UFormField label="Current password">
          <UInput v-model="currentPassword" type="password" autocomplete="current-password" class="w-full" :disabled="busy" required />
        </UFormField>
        <UFormField label="New password" :error="newPassword && newPassword === currentPassword ? 'Choose a different password' : undefined">
          <UInput v-model="newPassword" type="password" autocomplete="new-password" class="w-full" :disabled="busy" required />
          <PasswordRequirements :password="newPassword" />
        </UFormField>
        <UFormField label="Confirm new password" :error="confirmation && confirmation !== newPassword ? 'Passwords do not match' : undefined">
          <UInput v-model="confirmation" type="password" autocomplete="new-password" class="w-full" :disabled="busy" required />
        </UFormField>
        <p v-if="error" role="alert" class="text-sm text-error">{{ error }}</p>
      </form>
    </template>
    <template #footer>
      <div class="flex w-full justify-end gap-2">
        <UButton type="button" variant="ghost" :disabled="busy" @click="open = false">Cancel</UButton>
        <UButton type="submit" form="staff-change-password" :loading="busy" :disabled="busy || !canSubmit">Save password</UButton>
      </div>
    </template>
  </UModal>
</template>
