import { describe, expect, it } from 'vitest'
import { isStrongPassword, passwordRequirements } from '../app/utils/passwordPolicy'

describe('staff password policy', () => {
  it.each(['Abcd123!', 'LongerPass2027@', 'A1!' + 'b'.repeat(69)])('accepts %s', (password) => {
    expect(isStrongPassword(password)).toBe(true)
  })
  it.each(['Abc123!', 'abcd123!', 'ABCD123!', 'Abcdefg!', 'Abcd1234', 'Abcd123 ', 'A1!' + 'b'.repeat(70), 'A1!' + 'é'.repeat(35)])('rejects %s', (password) => {
    expect(isStrongPassword(password)).toBe(false)
  })
  it('updates each checklist rule independently', () => {
    expect(passwordRequirements('Abcd1234').find(rule => rule.key === 'special')?.met).toBe(false)
    expect(passwordRequirements('Abcd123!').every(rule => rule.met)).toBe(true)
  })
})
