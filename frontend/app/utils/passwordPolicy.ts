// Mirrors backend/app/core/auth/service.py.
export function passwordRequirements(password: string) {
  return [
    { key: 'length', label: 'At least 8 characters', met: Array.from(password).length >= 8 },
    { key: 'upper', label: 'At least one uppercase letter (A-Z)', met: /[A-Z]/.test(password) },
    { key: 'lower', label: 'At least one lowercase letter (a-z)', met: /[a-z]/.test(password) },
    { key: 'number', label: 'At least one number (0-9)', met: /[0-9]/.test(password) },
    { key: 'special', label: 'At least one special character (e.g. @ or !)', met: Array.from(password).some(c => {
      const n = c.charCodeAt(0)
      return (n >= 33 && n <= 47) || (n >= 58 && n <= 64) || (n >= 91 && n <= 96) || (n >= 123 && n <= 126)
    }) },
    { key: 'bytes', label: 'No more than 72 UTF-8 bytes', met: new TextEncoder().encode(password).length <= 72 }
  ]
}

export function isStrongPassword(password: string): boolean {
  return passwordRequirements(password).every(rule => rule.met)
}
