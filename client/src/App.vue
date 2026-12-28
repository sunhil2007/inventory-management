<template>
  <div class="app" :class="{ 'sidebar-collapsed': collapsed }">
    <AppSidebar
      v-model:collapsed="collapsed"
      :locked="isSmallScreen"
      :items="navItems"
      :brand="{ name: t('nav.companyName'), subtitle: t('nav.subtitle') }"
    >
      <template #footer>
        <button
          type="button"
          class="theme-toggle"
          :aria-label="isDark ? 'Switch to light theme' : 'Switch to dark theme'"
          :aria-pressed="isDark"
          @click="toggleTheme"
        >
          <!-- Icon shows the theme you would switch to: sun in dark, moon in light -->
          <svg v-if="isDark" class="theme-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
          </svg>
          <svg v-else class="theme-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
          </svg>
          <span class="theme-label">{{ isDark ? 'Light theme' : 'Dark theme' }}</span>
        </button>
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </template>
    </AppSidebar>

    <div class="app-content">
      <FilterBar />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import { useTheme } from './composables/useTheme'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import AppSidebar from './components/AppSidebar.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    AppSidebar
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const { theme, toggleTheme } = useTheme()
    const isDark = computed(() => theme.value === 'dark')
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    // userCollapsed is the saved preference (AppSidebar restores/persists it).
    // On narrow screens the rail is forced regardless of that preference, so
    // the effective `collapsed` is derived and the preference is never
    // overwritten by an automatic collapse.
    const userCollapsed = ref(false)
    const isSmallScreen = ref(false)
    const collapsed = computed({
      get: () => isSmallScreen.value || userCollapsed.value,
      set: (value) => { userCollapsed.value = value }
    })

    const SMALL_SCREEN_QUERY = '(max-width: 1024px)'
    let smallScreenMql = null
    const onSmallScreenChange = (e) => { isSmallScreen.value = e.matches }
    onMounted(() => {
      // matchMedia is read on mount so a missing window (SSR) cannot break setup
      smallScreenMql = window.matchMedia(SMALL_SCREEN_QUERY)
      isSmallScreen.value = smallScreenMql.matches
      smallScreenMql.addEventListener('change', onSmallScreenChange)
    })
    onUnmounted(() => {
      if (smallScreenMql) smallScreenMql.removeEventListener('change', onSmallScreenChange)
    })

    // Single source for sidebar links; paths match the router config
    const navItems = computed(() => [
      { to: '/', label: t('nav.overview'), icon: 'grid' },
      { to: '/inventory', label: t('nav.inventory'), icon: 'box' },
      { to: '/orders', label: t('nav.orders'), icon: 'cart' },
      { to: '/spending', label: t('nav.finance'), icon: 'wallet' },
      { to: '/demand', label: t('nav.demandForecast'), icon: 'trend' },
      { to: '/restocking', label: t('nav.restocking'), icon: 'refresh' },
      { to: '/reports', label: t('nav.reports'), icon: 'file' }
    ])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      isDark,
      toggleTheme,
      collapsed,
      isSmallScreen,
      navItems,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
:root {
  /* Neutrals */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-hover: #f1f5f9;
  --color-surface-alt: #f8fafc; /* table headers, subtle panels */
  --color-border-strong: #cbd5e1; /* hovered borders */
  --color-overlay: rgba(15, 23, 42, 0.5); /* modal backdrops */

  /* Brand / interactive */
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
  --color-focus-ring: #2563eb;

  /* Status */
  --color-success: #16a34a;
  --color-warning: #ca8a04;
  --color-danger: #dc2626;
  --color-info: #2563eb;

  /* Status soft backgrounds + readable text on them (badges, alerts) */
  --color-success-soft: #d1fae5;
  --color-success-text: #065f46;
  --color-warning-soft: #fed7aa;
  --color-warning-text: #92400e;
  --color-danger-soft: #fecaca;
  --color-danger-text: #991b1b;
  --color-info-soft: #dbeafe;
  --color-info-text: #1e40af;
  --color-neutral-soft: #e0e7ff;
  --color-neutral-text: #3730a3;

  /* Spacing: 4px base. Page padding 6, card padding 5, section gap 6, grid gap 4. */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;

  /* Shape and depth */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Type scale */
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 1rem;
  --text-lg: 1.25rem;
  --text-xl: 1.5rem;

  /* Layout */
  --sidebar-w: 240px;
  --sidebar-w-collapsed: 64px;
  --toolbar-h: 56px;
  --content-max: 1600px;

  /* Native controls and scrollbars follow the theme */
  color-scheme: light;
}

[data-theme="dark"] {
  --color-bg: #0f172a;
  --color-surface: #1e293b;
  --color-border: #334155;
  --color-text: #e2e8f0;
  --color-text-muted: #94a3b8;
  --color-hover: #273449;
  --color-surface-alt: #172033;
  --color-border-strong: #475569;
  --color-overlay: rgba(2, 6, 23, 0.7);

  --color-primary: #60a5fa;
  --color-primary-soft: rgba(96, 165, 250, 0.16);
  --color-focus-ring: #93c5fd;

  --color-success: #4ade80;
  --color-warning: #facc15;
  --color-danger: #f87171;
  --color-info: #60a5fa;

  --color-success-soft: rgba(74, 222, 128, 0.16);
  --color-success-text: #86efac;
  --color-warning-soft: rgba(250, 204, 21, 0.16);
  --color-warning-text: #fde047;
  --color-danger-soft: rgba(248, 113, 113, 0.16);
  --color-danger-text: #fca5a5;
  --color-info-soft: rgba(96, 165, 250, 0.16);
  --color-info-text: #93c5fd;
  --color-neutral-soft: rgba(129, 140, 248, 0.18);
  --color-neutral-text: #c7d2fe;

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.4);
  --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.5);

  color-scheme: dark;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Shell: sidebar | content */
.app {
  display: grid;
  grid-template-columns: var(--sidebar-w) 1fr;
  min-height: 100vh;
  transition: grid-template-columns 150ms ease;
}

/* The collapsed class sits on .app so the grid column and sidebar change together */
.app.sidebar-collapsed {
  grid-template-columns: var(--sidebar-w-collapsed) 1fr;
}

/* min-width: 0 lets wide tables scroll instead of stretching the grid */
.app-content {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max);
  margin: 0 auto;
  padding: var(--space-6);
}

/* Sidebar footer controls (LanguageSwitcher / ProfileMenu live in child
   components, so they are adapted from here with higher specificity) */
.app .sidebar-footer .language-switcher,
.app .sidebar-footer .profile-menu {
  width: 100%;
}

.app .sidebar-footer .language-button,
.app .sidebar-footer .profile-button {
  width: 100%;
  min-width: 0;
}

.app .sidebar-footer .profile-name {
  flex: 1;
  text-align: left;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.app .sidebar-footer .language-label {
  flex: 1;
  text-align: left;
}

/* Dropdowns open upward and rightward: the footer sits at the bottom of the
   viewport and the rail is too narrow to right-align a 280px menu */
.app .sidebar-footer .dropdown-menu {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: auto;
}

/* Theme toggle mirrors the language/profile button look (those live in child
   components, so its styles are defined here) */
.app .sidebar-footer .theme-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  padding: var(--space-2) var(--space-3);
  background: transparent;
  color: var(--color-text-muted);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font: inherit;
  font-size: var(--text-sm);
  cursor: pointer;
}

.app .sidebar-footer .theme-toggle:hover {
  background: var(--color-hover);
  color: var(--color-text);
}

.app .sidebar-footer .theme-toggle:focus-visible {
  outline: 2px solid var(--color-focus-ring);
  outline-offset: 2px;
}

.app .sidebar-footer .theme-icon {
  flex-shrink: 0;
}

.app .sidebar-footer .theme-label {
  flex: 1;
  text-align: left;
}

/* Collapsed rail: show icons/avatar only */
.app.sidebar-collapsed .sidebar-footer .theme-label,
.app.sidebar-collapsed .sidebar-footer .language-label,
.app.sidebar-collapsed .sidebar-footer .profile-name,
.app.sidebar-collapsed .sidebar-footer .chevron {
  display: none;
}

.app.sidebar-collapsed .sidebar-footer .theme-toggle,
.app.sidebar-collapsed .sidebar-footer .language-button,
.app.sidebar-collapsed .sidebar-footer .profile-button {
  justify-content: center;
  padding: var(--space-2);
}

.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

/* Shared card surface */
.stat-card,
.card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
}

.stat-card {
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-md);
}

.card {
  margin-bottom: var(--space-6);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: 2rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value { color: var(--color-warning); }
.stat-card.success .stat-value { color: var(--color-success); }
.stat-card.danger .stat-value { color: var(--color-danger); }
.stat-card.info .stat-value { color: var(--color-primary); }

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-base);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-surface-alt);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: var(--color-text-muted);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid var(--color-border);
  color: var(--color-text);
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-hover);
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.badge.warning {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.badge.danger {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.badge.info {
  background: var(--color-info-soft);
  color: var(--color-info-text);
}

.badge.increasing {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.badge.decreasing {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.badge.stable {
  background: var(--color-neutral-soft);
  color: var(--color-neutral-text);
}

.badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.badge.low {
  background: var(--color-info-soft);
  color: var(--color-info-text);
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--color-text-muted);
  font-size: 0.938rem;
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger);
  color: var(--color-danger-text);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}
</style>
