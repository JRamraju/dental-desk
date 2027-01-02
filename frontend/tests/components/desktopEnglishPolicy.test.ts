import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const read = (file: string) => readFileSync(resolve(__dirname, '../../', file), 'utf8')

describe('Dental Desk interface language and branding', () => {
  it('does not select the UI language from browser preferences', () => {
    expect(read('nuxt.config.ts')).toContain("defaultLocale: 'en'")
    expect(read('nuxt.config.ts')).toContain('detectBrowserLanguage: false')
    expect(read('app/plugins/locale.client.ts')).toContain("localStorage.setItem(STORAGE_KEYS.LOCALE, 'en')")
    expect(read('app/composables/useLocale.ts')).toContain("await setLocale('en')")
  })
  it('uses Dental Desk on the shared application and authentication surfaces', () => {
    for (const file of ['app/app.vue', 'app/layouts/default.vue', 'app/layouts/public.vue', 'app/pages/login.vue', 'app/pages/setup.vue', 'app/pages/set-password.vue']) {
      expect(read(file)).toContain('Dental Desk')
      expect(read(file)).not.toContain('DentalPin')
    }
    expect(JSON.parse(read('i18n/locales/en.json')).app.name).toBe('Dental Desk')
  })
})
