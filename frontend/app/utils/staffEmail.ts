/** Basic staff email format check; the backend remains authoritative. */
export function staffEmailFormatValid(value: string): boolean {
  const email = value.trim()
  if (email.length > 254) return false
  const parts = email.split('@')
  if (parts.length !== 2) return false
  const [local, domain] = parts
  if (!local || !domain || local.length > 64 || local.startsWith('.') || local.endsWith('.') || local.includes('..')) return false
  return /^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/.test(email)
}
