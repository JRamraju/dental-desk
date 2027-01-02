<script setup lang="ts">
import { communicationLanguages } from '../../utils/communicationLanguages'

const { t } = useI18n()
const { settings, loading, saving, fetch, update } = useCommunicationsSettings()

const language = ref('en')

watch(settings, (s) => {
  if (s) language.value = s.language || 'en'
})

onMounted(fetch)

async function save() {
  await update({ language: language.value })
}
</script>

<template>
  <UCard v-if="!loading">
    <div class="space-y-4">
      <div>
        <p class="font-medium">
          {{ t('notifications.communications.language.title') }}
        </p>
        <p class="text-xs text-[var(--ui-text-muted)] mt-1 max-w-xl">
          {{ t('notifications.communications.language.help') }}
        </p>
      </div>
      <UFormField :label="t('notifications.communications.language.label')">
        <USelect
          v-model="language"
          :items="communicationLanguages.filter(item => item.value === 'en' || item.value === language)"
          class="w-full max-w-xs"
        />
      </UFormField>
      <p v-if="settings && settings.language !== 'en'" class="text-sm text-muted">
        This clinic has a previously saved communication language. Select English and save to use English for future default communications.
      </p>
    </div>
    <template #footer>
      <div class="flex justify-end">
        <UButton
          color="primary"
          :loading="saving"
          @click="save"
        >
          {{ t('notifications.communications.language.save') }}
        </UButton>
      </div>
    </template>
  </UCard>
</template>
