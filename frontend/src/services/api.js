// Single place that talks to the FastAPI backend.

const API_BASE = import.meta.env.VITE_API_URL || '/api'

class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

async function request(path, { method = 'GET', body, isForm = false } = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: isForm ? undefined : { 'Content-Type': 'application/json' },
      body: isForm ? body : body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(
      'Could not reach the Budget Buddy server. Is the backend running on port 8000?',
      0,
    )
  }

  let data = null
  try {
    data = await response.json()
  } catch {
    data = null
  }

  if (!response.ok) {
    const detail = data && data.detail
    let message = `Request failed (${response.status})`
    if (typeof detail === 'string') message = detail
    else if (Array.isArray(detail)) message = detail.map((d) => d.msg || 'Invalid value').join('; ')
    throw new ApiError(message, response.status)
  }
  return data
}

function query(params) {
  const clean = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''),
  )
  const qs = new URLSearchParams(clean).toString()
  return qs ? `?${qs}` : ''
}

export const api = {
  health: () => request('/health'),
  categories: () => request('/categories'),

  listTransactions: (params = {}) => request(`/transactions${query(params)}`),
  createTransaction: (tx) => request('/transactions', { method: 'POST', body: tx }),
  createBulk: (items, source = 'manual') =>
    request('/transactions/bulk', { method: 'POST', body: { items, source } }),
  updateTransaction: (id, tx) => request(`/transactions/${id}`, { method: 'PATCH', body: tx }),
  deleteTransaction: (id) => request(`/transactions/${id}`, { method: 'DELETE' }),
  clearTransactions: () => request('/transactions', { method: 'DELETE' }),

  summary: (days = 14) => request(`/analytics/summary${query({ days })}`),
  insights: () => request('/analytics/insights'),

  parse: (text, provider = 'auto') =>
    request('/ai/parse', { method: 'POST', body: { text, provider } }),
  transcribe: (blob, filename = 'recording.webm') => {
    const form = new FormData()
    form.append('file', blob, filename)
    return request('/ai/transcribe', { method: 'POST', body: form, isForm: true })
  },

  seedDemo: () => request('/demo/seed', { method: 'POST' }),

  // Phase 5: goals, plans, what-if, weekly reflection
  goals: () => request('/goals'),
  createGoal: (goal) => request('/goals', { method: 'POST', body: goal }),
  updateGoal: (id, patch) => request(`/goals/${id}`, { method: 'PATCH', body: patch }),
  contributeToGoal: (id, amount) =>
    request(`/goals/${id}/contribute`, { method: 'POST', body: { amount } }),
  deleteGoal: (id) => request(`/goals/${id}`, { method: 'DELETE' }),

  budgets: () => request('/budgets'),
  setBudget: (category, amount) =>
    request(`/budgets/${encodeURIComponent(category)}`, { method: 'PUT', body: { amount } }),
  deleteBudget: (category) =>
    request(`/budgets/${encodeURIComponent(category)}`, { method: 'DELETE' }),

  whatIf: (payload) => request('/analytics/whatif', { method: 'POST', body: payload }),
  reflection: () => request('/analytics/reflection'),
}

export { ApiError }
