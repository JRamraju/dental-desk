<script setup lang="ts">
/** Shared, masked-by-default staff password input. Forward form attributes to UInput. */
defineOptions({ inheritAttrs: false })
const model = defineModel<string>({ required: true })
const visible = ref(false)
watch(model, value => { if (!value) visible.value = false })
</script>

<template>
  <UInput
    v-bind="$attrs"
    v-model="model"
    :type="visible ? 'text' : 'password'"
  >
    <template #trailing>
      <UButton
        type="button"
        color="neutral"
        variant="ghost"
        size="xs"
        :icon="visible ? 'i-lucide-eye-off' : 'i-lucide-eye'"
        :aria-label="visible ? 'Hide password' : 'Show password'"
        :title="visible ? 'Hide password' : 'Show password'"
        :aria-pressed="visible"
        @click="visible = !visible"
      />
    </template>
  </UInput>
</template>
