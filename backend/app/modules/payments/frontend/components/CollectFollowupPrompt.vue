<script setup lang="ts">
/** Payment choices after a visit. The clinical ledger records earned charges
 * independently. Deferring collection never manufactures a payment or invoice. */
const props = defineProps<{
  appointment: {
    id: string
    patient_id?: string | null
    patient?: { id: string, first_name?: string, last_name?: string } | null
  }
}>()
const { can } = usePermissions()
const api = useApi()
const { format: formatMoney } = useCurrency()
const showPayment = ref(false)
const collected = ref(false)
const deferred = ref(false)
const loading = ref(false)
const failed = ref(false)
const pendingAmount = ref<number | null>(null)
let requestVersion = 0
const patientId = computed(() => props.appointment.patient_id ?? props.appointment.patient?.id ?? null)
const patientName = computed(() => {
  const p = props.appointment.patient
  return p ? [p.first_name, p.last_name].filter(Boolean).join(' ') || undefined : undefined
})
const ledgerLink = computed(() => ({
  path: `/patients/${patientId.value}`,
  query: { tab: 'administration', adminMode: 'payments' }
}))
async function refreshBalance() {
  const id = patientId.value
  const version = ++requestVersion
  pendingAmount.value = null
  failed.value = false
  if (!id) { loading.value = false; return }
  loading.value = true
  try {
    const res = await api.get<{ data: { clinic_receivable: string | number } }>(
      `/api/v1/payments/patients/${id}/ledger`, { errorToast: false }
    )
    if (version !== requestVersion) return
    const amount = Number(res.data.clinic_receivable)
    if (!Number.isFinite(amount) || amount < 0) throw new Error('Invalid balance')
    pendingAmount.value = amount
  } catch {
    if (version === requestVersion) failed.value = true
  } finally {
    if (version === requestVersion) loading.value = false
  }
}
watch(() => [props.appointment.id, patientId.value], () => {
  collected.value = false
  deferred.value = false
  showPayment.value = false
  void refreshBalance()
}, { immediate: true })
onBeforeUnmount(() => { requestVersion++ })
async function openPayment() {
  const id = patientId.value
  await refreshBalance()
  if (id === patientId.value && !failed.value) showPayment.value = true
}
async function payLater() {
  await refreshBalance()
  deferred.value = true
  collected.value = false
}
function onCreated() {
  showPayment.value = false
  collected.value = true
  deferred.value = false
  void refreshBalance()
}
</script>

<template>
  <div v-if="patientId" class="space-y-3 rounded-lg border border-default p-4">
    <div class="flex items-center gap-2 font-semibold">
      <UIcon name="i-lucide-wallet" class="size-4" />
      Payment after visit
    </div>
    <div class="rounded-lg bg-elevated p-3">
      <p class="text-sm text-muted">Patient outstanding clinical charges</p>
      <USkeleton v-if="loading" class="mt-1 h-7 w-28" />
      <p v-else-if="pendingAmount !== null" class="mt-1 text-xl font-semibold tabular-nums">
        {{ formatMoney(pendingAmount) }}
      </p>
      <p v-else class="mt-1 text-sm text-error">
        Balance unavailable. Open the patient ledger to verify it.
      </p>
      <p class="mt-1 text-xs text-muted">
        Includes all outstanding posted clinical charges for this patient, not just this appointment. Mark linked treatments performed before collecting.
      </p>
    </div>
    <p v-if="failed" class="text-sm text-muted">Balance could not be refreshed. Do not assume that nothing is due.</p>
    <div class="flex flex-wrap items-center gap-2">
      <UButton icon="i-lucide-hand-coins" :disabled="loading" @click="openPayment">
        Pay now / partial payment
      </UButton>
      <UButton color="neutral" variant="outline" icon="i-lucide-clock" :disabled="loading" @click="payLater">
        Pay later
      </UButton>
      <UButton color="neutral" variant="ghost" icon="i-lucide-refresh-cw" :loading="loading" @click="refreshBalance">
        Refresh
      </UButton>
    </div>
    <p v-if="collected" role="status" class="text-sm text-success">
      Payment recorded. Any remaining unpaid charges stay in the patient ledger.
    </p>
    <p v-if="deferred" role="status" class="text-sm text-muted">
      No payment recorded. Existing charges remain in the patient ledger. Review and issue the invoice with the agreed due date if billing is required.
    </p>
    <div class="flex flex-wrap gap-2">
      <UButton v-if="can('payments.record.read') && can('patients.read')" :to="ledgerLink" variant="link" size="sm">
        View patient payments
      </UButton>
      <UButton v-if="can('billing.read')" :to="{ path: '/invoices', query: { status: 'draft' } }" variant="link" size="sm">
        Review draft invoices
      </UButton>
    </div>
    <PaymentCreateModal
      v-model:open="showPayment"
      :default-patient-id="patientId"
      :default-patient-name="patientName"
      :default-amount="pendingAmount ?? undefined"
      :suggested-amount="pendingAmount && pendingAmount > 0 ? pendingAmount : undefined"
      @created="onCreated"
    />
  </div>
</template>
