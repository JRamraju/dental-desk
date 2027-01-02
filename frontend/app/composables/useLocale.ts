import { STORAGE_KEYS } from '~/constants/storage'
import type { CodeLang } from '~/types'

export function useLocale() {
  const { locale, setLocale } = useI18n()
  const availableLocales = computed(() => [{ code: 'en' as CodeLang, name: 'English' }])

  async function changeLocale(_code: CodeLang): Promise<void> {
    if (import.meta.client) localStorage.setItem(STORAGE_KEYS.LOCALE, 'en')
    if (locale.value !== 'en') await setLocale('en')
  }

  return {
    locale,
    currentLocale: computed(() => locale.value),
    availableLocales,
    changeLocale
  }
}
