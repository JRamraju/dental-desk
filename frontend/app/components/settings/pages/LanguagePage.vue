<script setup lang="ts">
const { t } = useI18n()
</script>

<template>
  <SectionCard icon="i-lucide-languages" :title="t('settings.language')">
    <div class="flex items-center gap-2">
      <UIcon name="i-lucide-check-circle" class="text-success" />
      <span class="font-medium">English</span>
    </div>
    <p class="mt-2 text-caption text-subtle">
      Dental Desk uses English for the application interface.
    </p>
  </SectionCard>
</template>
