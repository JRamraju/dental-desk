<script setup lang="ts">
defineProps<{ ctx?: unknown }>()
const api = useApi()
const { format: formatMoney } = useCurrency()
const totals = ref<{ count: number, balance_due: string | number } | null>(null)
const pending = ref(true)
const failed = ref(false)
async function load() {
  pending.value = true
  failed.value = false
  try {
    const response = await api.get<{ data: { count: number, balance_due: string | number } }>(
      '/api/v1/reports/billing/outstanding', { errorToast: false }
    )
    totals.value = response.data
  } catch {
    totals.value = null
    failed.value = true
  } finally {
    pending.value = false
  }
}
onMounted(load)
</script>

<template>
  <NuxtLink
    to="/reports/billing"
    class="block rounded-token-lg px-4 py-3 bg-surface ring-1 ring-[var(--color-border)] shadow-[var(--shadow-sm)] hover:ring-[var(--color-border-strong)] focus-visible:ring-2 focus-visible:ring-primary"
  >
    <div class="flex items-center justify-between gap-2 mb-1">
      <p class="text-caption text-subtle">Total outstanding invoices</p>
      <UIcon name="i-lucide-wallet" class="size-4 text-subtle" />
    </div>
    <USkeleton v-if="pending" class="h-8 w-24 mb-2" />
    <p v-else-if="failed" class="text-sm text-error">Balance unavailable</p>
    <template v-else-if="totals">
      <p class="text-display tnum break-words">{{ formatMoney(Number(totals.balance_due)) }}</p>
      <p class="text-caption text-subtle mt-1">{{ totals.count }} unpaid invoice(s)</p>
    </template>
    <p class="text-xs text-muted mt-1">Includes overdue invoices; excludes unissued drafts.</p>
  </NuxtLink>
</template>
