import { mount } from '@vue/test-utils'
import { mockNuxtImport } from '@nuxt/test-utils/runtime'
import { expect, it, vi } from 'vitest'
import { ref } from 'vue'
import UsersPage from '~/components/settings/pages/UsersPage.vue'

const { updateUser } = vi.hoisted(() => ({ updateUser: vi.fn() }))
mockNuxtImport('useAuth', () => () => ({ user: ref({ id: 'admin' }) }))
mockNuxtImport('usePermissions', () => () => ({ isAdmin: ref(true) }))
mockNuxtImport('useMfa', () => () => ({ request: vi.fn(), message: vi.fn() }))
mockNuxtImport('useI18n', () => () => ({ t: (key: string) => key, locale: ref('en') }))
mockNuxtImport('useUsers', () => () => ({
  users: ref([]), isLoading: ref(false), availableRoles: [], fetchUsers: vi.fn(), updateUser
}))

it('closes an unchanged edit without an update request', async () => {
  const page = mount(UsersPage, { global: { stubs: { UButton: true, UModal: true, UserCreateModal: true } } })
  const state = page.vm.$.setupState
  state.openEdit({ id: '1', email: 'test@example.org', first_name: 'Test', last_name: 'User', role: 'dentist', is_active: true, is_professional: true })
  await state.handleUpdate()
  expect(updateUser).not.toHaveBeenCalled()
  expect(state.showEdit).toBe(false)
  expect(state.editing).toBeNull()
  page.unmount()
})


it('archives and reactivates through the existing status-only API', async () => {
  updateUser.mockReset()
  const user = { id: '1', email: 'staff@example.org', first_name: 'Test', last_name: 'User', role: 'dentist', is_active: true, is_professional: true }
  const page = mount(UsersPage, { global: { stubs: { UButton: true, UModal: true, UserCreateModal: true } } })
  const state = page.vm.$.setupState
  updateUser.mockResolvedValue({ ...user, is_active: false })
  state.openStatusChange(user)
  await state.confirmStatusChange()
  expect(updateUser).toHaveBeenLastCalledWith('1', { is_active: false })
  expect(state.statusTarget).toBeNull()
  updateUser.mockResolvedValue(user)
  state.openStatusChange({ ...user, is_active: false })
  await state.confirmStatusChange()
  expect(updateUser).toHaveBeenLastCalledWith('1', { is_active: true })
  expect(state.statusTarget).toBeNull()
  state.openStatusChange({ ...user, id: 'admin' })
  expect(state.statusTarget).toBeNull()
  page.unmount()
})
