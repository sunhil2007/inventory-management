<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

// Raw state in refs, everything else derived
const forecasts = ref([])
const budget = ref(0)
const loading = ref(true)
const error = ref(null)
const submitting = ref(false)
const submitError = ref(null)
const placedOrder = ref(null)

const money = (amount) => formatCurrency(amount, currentCurrency.value)

// Only items forecast to GROW need restocking. Items with decreasing demand have
// no shortfall (negative), so they are excluded rather than netted against the others.
const shortfallItems = computed(() => {
  return forecasts.value
    .filter(f => f.forecasted_demand > f.current_demand)
    .map(f => {
      const quantity = f.forecasted_demand - f.current_demand
      return {
        sku: f.item_sku,
        name: f.item_name,
        quantity,
        unit_cost: f.unit_cost,
        lead_time_days: f.lead_time_days,
        line_cost: quantity * f.unit_cost
      }
    })
    .sort((a, b) => b.quantity - a.quantity)
})

// Slider max: cost of ordering the full shortfall of every item
const maxBudget = computed(() => {
  const total = shortfallItems.value.reduce((sum, i) => sum + i.line_cost, 0)
  return Math.ceil(total / 1000) * 1000
})

// Greedy by shortfall (descending): take an item if its whole line cost fits in the
// remaining budget; otherwise skip it and keep trying smaller-shortfall items.
const recommendations = computed(() => {
  let remaining = budget.value
  const picked = []
  for (const item of shortfallItems.value) {
    if (item.line_cost <= remaining) {
      picked.push(item)
      remaining -= item.line_cost
    }
  }
  return picked
})

const totalSpend = computed(() => recommendations.value.reduce((s, i) => s + i.line_cost, 0))
const remainingBudget = computed(() => budget.value - totalSpend.value)
const orderLeadTime = computed(() =>
  recommendations.value.reduce((max, i) => Math.max(max, i.lead_time_days), 0)
)
const canSubmit = computed(() => recommendations.value.length > 0 && !submitting.value)

const formatDate = (value) => {
  const d = new Date(value)
  if (isNaN(d.getTime())) return value
  return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric', month: 'short', day: 'numeric'
  })
}

const loadForecasts = async () => {
  try {
    loading.value = true
    error.value = null
    forecasts.value = await api.getDemandForecasts()
    // Keep the budget within the (possibly changed) slider range
    budget.value = Math.min(budget.value, maxBudget.value)
  } catch (err) {
    error.value = 'Failed to load demand forecasts: ' + err.message
  } finally {
    loading.value = false
  }
}

const placeOrder = async () => {
  if (!canSubmit.value) return
  submitting.value = true
  submitError.value = null
  placedOrder.value = null
  try {
    placedOrder.value = await api.createRestockingOrder({
      budget: budget.value,
      items: recommendations.value.map(i => ({ sku: i.sku, quantity: i.quantity }))
    })
    await loadForecasts()
  } catch (err) {
    submitError.value = err.response?.data?.detail || t('restocking.failed')
  } finally {
    submitting.value = false
  }
}

onMounted(loadForecasts)
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading && !forecasts.length" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div v-if="placedOrder" class="notice success" role="status">
        {{ t('restocking.success', { number: placedOrder.order_number, date: formatDate(placedOrder.expected_delivery) }) }}
      </div>
      <div v-if="submitError" class="notice danger" role="alert">{{ submitError }}</div>

      <div class="card budget-card">
        <div class="budget-row">
          <label for="budget" class="budget-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ money(budget) }}</span>
        </div>
        <input
          id="budget"
          v-model.number="budget"
          type="range"
          min="0"
          :max="maxBudget"
          step="1000"
          class="slider"
        />
        <div class="budget-hint">{{ t('restocking.budgetHint', { max: money(maxBudget) }) }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalSpend') }}</div>
          <div class="stat-value">{{ money(totalSpend) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(remainingBudget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.orderLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: orderLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }} ({{ recommendations.length }})</h3>
          <button class="place-btn" :disabled="!canSubmit" @click="placeOrder">
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div v-if="!shortfallItems.length" class="empty">{{ t('restocking.noShortfall') }}</div>
        <div v-else-if="!recommendations.length" class="empty">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineCost') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td class="num">{{ item.quantity.toLocaleString() }}</td>
                <td class="num">{{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</td>
                <td class="num"><strong>{{ money(item.line_cost) }}</strong></td>
                <td class="num">{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-weight: 600;
  color: var(--color-text);
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-text);
}

.slider {
  width: 100%;
  accent-color: var(--color-primary);
}

.budget-hint {
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.num {
  text-align: right;
}

.empty {
  padding: 2rem;
  text-align: center;
  color: var(--color-text-muted);
}

.place-btn {
  padding: 0.5rem 1rem;
  background: var(--color-primary);
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 500;
  cursor: pointer;
}

.place-btn:hover:not(:disabled) {
  background: var(--color-primary);
  /* No darker-primary token exists; brightness keeps the hover cue in both themes */
  filter: brightness(0.9);
}

.place-btn:disabled {
  background: var(--color-border-strong);
  cursor: not-allowed;
}

.notice {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.875rem;
  border: 1px solid;
}

.notice.success {
  background: var(--color-success-soft);
  border-color: var(--color-success);
  color: var(--color-success-text);
}

.notice.danger {
  background: var(--color-danger-soft);
  border-color: var(--color-danger);
  color: var(--color-danger-text);
}
</style>
