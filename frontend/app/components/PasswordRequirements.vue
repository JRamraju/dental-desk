<script setup lang="ts">
import { passwordRequirements } from '~/utils/passwordPolicy'

const props = defineProps<{ password: string }>()
const rules = computed(() => passwordRequirements(props.password))
</script>

<template>
  <ul
    class="mt-2 space-y-1 text-xs"
    aria-label="Password requirements"
    aria-live="polite"
  >
    <li
      v-for="rule in rules"
      :key="rule.key"
      class="flex items-start gap-2"
      :class="rule.met && password ? 'text-success' : 'text-muted'"
    >
      <UIcon
        :name="rule.met && password ? 'i-lucide-check-circle' : 'i-lucide-circle'"
        class="size-4 shrink-0"
        aria-hidden="true"
      />
      <span class="sr-only">{{ rule.met && password ? 'Met: ' : 'Not met: ' }}</span>
      <span>{{ rule.label }}</span>
    </li>
  </ul>
</template>
