import { STORAGE_KEYS } from '~/constants/storage'
import type { Composer } from 'vue-i18n'

export default defineNuxtPlugin(async (nuxtApp) => {
  const i18n = nuxtApp.$i18n as Composer
  // Overwrite legacy Spanish or other saved UI preferences without clearing
  // authentication, clinic settings, or any other local storage.
  try {
    localStorage.setItem(STORAGE_KEYS.LOCALE, 'en')
  } catch {
    // English is also the server default if storage is unavailable.
  }
  if (i18n.locale.value !== 'en') await i18n.setLocale('en')
})
