<template>
  <aside class="sidebar" :class="{ collapsed }">
    <div class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true">{{ brand.name.charAt(0) }}</span>
      <div v-if="!collapsed" class="brand-text" :title="brand.subtitle ? `${brand.name} - ${brand.subtitle}` : brand.name">
        <span class="brand-name">{{ brand.name }}</span>
        <span v-if="brand.subtitle" class="brand-subtitle">{{ brand.subtitle }}</span>
      </div>
    </div>

    <nav class="sidebar-nav" aria-label="Main">
      <router-link
        v-for="item in items"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :title="collapsed ? item.label : undefined"
        :aria-label="item.label"
      >
        <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="d in iconPaths(item.icon)" :key="d" :d="d" />
        </svg>
        <span v-if="!collapsed" class="nav-label">{{ item.label }}</span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <slot name="footer" />
      <button
        v-if="!locked"
        type="button"
        class="collapse-btn"
        :aria-expanded="!collapsed"
        :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        @click="toggle"
      >
        <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path :d="collapsed ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'" />
        </svg>
      </button>
    </div>
  </aside>
</template>

<script setup>
import { onMounted } from 'vue'

const props = defineProps({
  items: { type: Array, required: true },
  brand: { type: Object, default: () => ({ name: 'App', subtitle: '' }) },
  collapsed: { type: Boolean, default: false },
  // When true the rail is forced (small screens) and the toggle is hidden
  locked: { type: Boolean, default: false }
})
const emit = defineEmits(['update:collapsed'])

const STORAGE_KEY = 'sidebar-collapsed'

// localStorage can throw (blocked storage, private mode), so every access is
// wrapped; a failure just means the preference is not remembered.
function readStored() {
  try { return localStorage.getItem(STORAGE_KEY) === '1' } catch { return false }
}
function writeStored(value) {
  try { localStorage.setItem(STORAGE_KEY, value ? '1' : '0') } catch { /* ignore */ }
}

// Restore the saved state once on mount instead of in setup so server-side
// rendering (no window) cannot break.
onMounted(() => {
  const stored = readStored()
  if (stored !== props.collapsed) emit('update:collapsed', stored)
})

// Persist only on an explicit click. Watching the prop would also save the
// automatic small-screen collapse and overwrite the user's real preference.
function toggle() {
  const next = !props.collapsed
  writeStored(next)
  emit('update:collapsed', next)
}

// Small built-in icon set (24x24 stroke paths). Add entries as needed; an
// unknown name falls back to a plain dot so a typo never renders blank.
const ICONS = {
  grid: ['M4 4h7v7H4z', 'M13 4h7v7h-7z', 'M4 13h7v7H4z', 'M13 13h7v7h-7z'],
  box: ['M21 8l-9-5-9 5v8l9 5 9-5z', 'M3 8l9 5 9-5', 'M12 13v8'],
  cart: ['M5 6h16l-2 9H7z', 'M5 6L4 3H2', 'M9 20h.01', 'M17 20h.01'],
  wallet: ['M3 7h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z', 'M3 7l13-3v3', 'M16 14h2'],
  trend: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'],
  refresh: ['M20 11a8 8 0 0 0-14-4L4 9', 'M4 4v5h5', 'M4 13a8 8 0 0 0 14 4l2-2', 'M20 20v-5h-5'],
  file: ['M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z', 'M14 3v5h5', 'M9 13h6', 'M9 17h6']
}
function iconPaths(name) {
  return ICONS[name] || ['M12 12h.01']
}
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  /* No overflow:hidden here: footer dropdown menus must be able to extend
     outside the rail. z-index keeps them above the sticky toolbar. */
  z-index: 60;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--toolbar-h);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
}
.brand-mark {
  flex: none;
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  background: var(--color-primary);
  color: #fff;
  font-weight: 700;
}
/* min-width: 0 on the flex child plus overflow hidden is what lets the
   ellipsis actually engage; without it the text just overflows the sidebar. */
.brand-text { display: flex; flex-direction: column; min-width: 0; overflow: hidden; }
.brand-name,
.brand-subtitle { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.brand-name { font-weight: 700; color: var(--color-text); }
.brand-subtitle { font-size: var(--text-xs); color: var(--color-text-muted); }

.sidebar-nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-3);
  overflow-y: auto;
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: 500;
  white-space: nowrap;
}
.nav-item:hover { background: var(--color-hover); color: var(--color-text); }
/* router-link-exact-active marks the current route; "/" would otherwise be
   active on every page if the non-exact class were used. */
.nav-item.router-link-exact-active,
.nav-item[aria-current='page'] {
  background: var(--color-primary-soft);
  color: var(--color-primary);
}
.nav-item.router-link-exact-active::before {
  content: '';
  position: absolute;
  left: calc(var(--space-3) * -1);
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-primary);
}
.nav-icon { flex: none; width: 20px; height: 20px; }

.sidebar.collapsed .nav-item { justify-content: center; padding: 0; }
.sidebar.collapsed .sidebar-brand { justify-content: center; padding: 0; }
.sidebar-nav { overflow-x: hidden; }

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}
.sidebar.collapsed .sidebar-footer { align-items: center; }

.collapse-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 36px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text-muted);
  cursor: pointer;
}
.collapse-btn:hover { background: var(--color-hover); color: var(--color-text); }

.nav-item:focus-visible,
.collapse-btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}
</style>
