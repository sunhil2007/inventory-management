import { ref } from 'vue'

const STORAGE_KEY = 'theme'

// localStorage can throw (blocked storage, private mode), so every access is
// wrapped; a failure just means the choice is not remembered.
function readStored() {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return value === 'dark' || value === 'light' ? value : null
  } catch {
    return null
  }
}

function writeStored(value) {
  try { localStorage.setItem(STORAGE_KEY, value) } catch { /* ignore */ }
}

// With no saved choice, follow the OS preference. matchMedia is guarded so a
// missing window (SSR/tests) falls back to light instead of throwing.
function systemTheme() {
  try {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  } catch {
    return 'light'
  }
}

// Module-level ref so every caller shares one theme state.
const theme = ref(readStored() || systemTheme())

// Tokens are keyed off data-theme on <html> so they cascade to teleported
// elements (modals) that render outside the app root.
function apply(value) {
  document.documentElement.dataset.theme = value
}

apply(theme.value)

export function useTheme() {
  // Persist only on an explicit toggle, so merely following the OS setting
  // never overwrites a later change of the user's system preference.
  function toggleTheme() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    writeStored(theme.value)
    apply(theme.value)
  }

  return { theme, toggleTheme }
}
