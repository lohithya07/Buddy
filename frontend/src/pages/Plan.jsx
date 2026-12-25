import { useCallback, useEffect, useState } from 'react'
import { AlertCircle, Check, Pencil, Plus, Target, Trash2 } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../components/Toast'
import ConfirmDialog from '../components/Modal'
import EmptyState from '../components/EmptyState'
import MoneyNav from '../components/MoneyNav'
import { categoryMeta } from '../theme'
import { formatINR } from '../utils/format'

const STATUS = {
  on_track: {
    label: 'On track',
    color: '#1c7a63',
    tint: 'var(--mint-soft)',
    bar: 'linear-gradient(90deg, #4fc4a2, #b7e4d0)',
  },
  near: {
    label: 'Close to plan',
    color: '#a35c15',
    tint: 'var(--amber-soft)',
    bar: 'linear-gradient(90deg, #f2a45c, #f8c58d)',
  },
  over: {
    label: 'Over plan',
    color: '#b3262b',
    tint: 'var(--danger-soft)',
    bar: 'linear-gradient(90deg, #e5484d, #f08a8d)',
  },
}

export default function Plan() {
  const [data, setData] = useState(null)
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ category: '', amount: '' })
  const [saving, setSaving] = useState(false)
  const [editingCategory, setEditingCategory] = useState(null)
  const [editAmount, setEditAmount] = useState('')
  const [pendingDelete, setPendingDelete] = useState(null)
  const [deleting, setDeleting] = useState(false)
  const { push } = useToast()

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [overview, categoryList] = await Promise.all([api.budgets(), api.categories()])
      setData(overview)
      setCategories(categoryList.map((c) => c.name))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const planFor = (category) => data?.items.find((item) => item.category === category)

  const chooseCategory = (category) => {
    const existing = planFor(category)
    setForm({ category, amount: existing ? String(existing.planned) : '' })
  }

  const savePlan = async (event) => {
    event.preventDefault()
    const amount = Number(form.amount)
    if (!form.category) {
      push('Pick a category first.', { error: true })
      return
    }
    if (!(amount > 0)) {
      push('Enter a plan amount above zero.', { error: true })
      return
    }
    setSaving(true)
    try {
      await api.setBudget(form.category, amount)
      setData(await api.budgets())
      push(`Plan saved: ${form.category} ${formatINR(amount)} a month`)
      setForm({ category: '', amount: '' })
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setSaving(false)
    }
  }

  const saveEdit = async (category) => {
    const amount = Number(editAmount)
    if (!(amount > 0)) {
      push('Enter a plan amount above zero.', { error: true })
      return
    }
    setSaving(true)
    try {
      await api.setBudget(category, amount)
      setData(await api.budgets())
      setEditingCategory(null)
      push(`Plan updated: ${category} ${formatINR(amount)} a month`)
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setSaving(false)
    }
  }

  const confirmDelete = async () => {
    if (!pendingDelete) return
    setDeleting(true)
    try {
      await api.deleteBudget(pendingDelete.category)
      setData(await api.budgets())
      push(`Removed the ${pendingDelete.category} plan`)
      setPendingDelete(null)
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setDeleting(false)
    }
  }

  const items = data?.items || []
  const unplanned = data?.unplanned || []
  const totalPlanned = data?.total_planned || 0
  const totalSpent = data?.total_spent || 0
  const totalLeft = Math.round((totalPlanned - totalSpent) * 100) / 100
  const totalPct = totalPlanned > 0 ? Math.min(100, (totalSpent / totalPlanned) * 100) : 0
  const counts = {
    on_track: items.filter((i) => i.status === 'on_track').length,
    near: items.filter((i) => i.status === 'near').length,
    over: items.filter((i) => i.status === 'over').length,
  }
  const existingForForm = form.category ? planFor(form.category) : null

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Plan vs Reality</p>
          <h1>Your monthly plans</h1>
          <p className="sub">
            Set a monthly amount per category and compare it with what you have recorded this month.
            {data ? ` Showing ${data.month_label} so far.` : ''}
          </p>
        </div>
      </header>

      <MoneyNav />

      {error && (
        <div className="banner banner-error" role="alert" style={{ marginBottom: 18 }}>
          <AlertCircle size={17} />
          <div>
            {error}{' '}
            <button type="button" className="card-link" onClick={load}>
              Try again
            </button>
          </div>
        </div>
      )}

      <section className="card" style={{ marginBottom: 20 }}>
        <div className="card-head">
          <div>
            <div className="card-title">Set or update a plan</div>
            <div className="card-sub">One monthly amount per category. Saving replaces the old plan.</div>
          </div>
        </div>
        <form onSubmit={savePlan} className="plan-form">
          <div className="field">
            <label className="label" htmlFor="plan-category">
              Category
            </label>
            <select
              id="plan-category"
              className="select"
              value={form.category}
              onChange={(event) => chooseCategory(event.target.value)}
            >
              <option value="">Choose a category…</option>
              {categories.map((name) => (
                <option key={name} value={name}>
                  {name}
                  {planFor(name) ? ' (has a plan)' : ''}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="plan-amount">
              Monthly plan (₹)
            </label>
            <input
              id="plan-amount"
              className="input input-amount"
              type="number"
              inputMode="decimal"
              min="0"
              step="10"
              placeholder="500"
              value={form.amount}
              onChange={(event) => setForm({ ...form, amount: event.target.value })}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={saving || !form.category}>
            <Check size={16} /> {saving ? 'Saving…' : existingForForm ? 'Replace plan' : 'Save plan'}
          </button>
        </form>
        {existingForForm && (
          <p className="card-sub" style={{ marginTop: 10 }}>
            {form.category} already has a plan of {formatINR(existingForForm.planned)} — saving will
            replace it.
          </p>
        )}
      </section>

      {loading && !data && (
        <>
          <div className="skeleton" style={{ height: 96, borderRadius: 22, marginBottom: 20 }} />
          <div className="skeleton" style={{ height: 240, borderRadius: 22 }} />
        </>
      )}

      {data && (
        <>
          {items.length > 0 && (
            <>
              <div className="week-strip">
                <div className="week-cell">
                  <div className="stat-label">Total planned · {data.month_label}</div>
                  <div className="stat-value num">{formatINR(totalPlanned)}</div>
                </div>
                <div className="week-cell">
                  <div className="stat-label">Recorded so far</div>
                  <div className="stat-value num">{formatINR(totalSpent)}</div>
                </div>
                <div className="week-cell">
                  <div className="stat-label">{totalLeft >= 0 ? 'Left in your plans' : 'Over your plans'}</div>
                  <div className="stat-value num">{formatINR(Math.abs(totalLeft))}</div>
                </div>
              </div>

              <section className="card" style={{ marginBottom: 20 }}>
                <div className="card-head">
                  <div>
                    <div className="card-title">Plans by category</div>
                    <div className="card-sub">
                      {counts.on_track} on track · {counts.near} close to plan · {counts.over} over
                      plan
                    </div>
                  </div>
                </div>

                <div className="progress" aria-hidden="true" style={{ marginBottom: 18 }}>
                  <div
                    className="progress-fill"
                    style={{
                      width: `${Math.max(totalPct, 2)}%`,
                      background: totalLeft < 0 ? STATUS.over.bar : 'linear-gradient(90deg, #8b82d9, #b7e4d0)',
                    }}
                  />
                </div>

                {items.map((item) => {
                  const meta = categoryMeta(item.category)
                  const Icon = meta.icon
                  const status = STATUS[item.status] || STATUS.on_track
                  const pct = Math.min(100, Math.round(item.share * 100))
                  return (
                    <div className="plan-row" key={item.category}>
                      <span className="cat-icon" style={{ background: meta.tint, color: meta.color }}>
                        <Icon size={18} />
                      </span>

                      {editingCategory === item.category ? (
                        <div className="plan-edit">
                          <label className="label" htmlFor={`plan-edit-${item.category}`}>
                            Monthly plan for {item.category} (₹)
                          </label>
                          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                            <input
                              id={`plan-edit-${item.category}`}
                              className="input input-amount"
                              type="number"
                              inputMode="decimal"
                              min="0"
                              step="10"
                              value={editAmount}
                              onChange={(event) => setEditAmount(event.target.value)}
                              style={{ maxWidth: 160 }}
                            />
                            <button
                              type="button"
                              className="btn btn-lav btn-sm"
                              onClick={() => saveEdit(item.category)}
                              disabled={saving}
                            >
                              Save
                            </button>
                            <button
                              type="button"
                              className="btn btn-ghost btn-sm"
                              onClick={() => setEditingCategory(null)}
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="plan-main">
                            <div className="plan-head">
                              <strong>{item.category}</strong>
                              <span className="card-sub">
                                {formatINR(item.spent)} of {formatINR(item.planned)} ·{' '}
                                {item.record_count} {item.record_count === 1 ? 'record' : 'records'}
                              </span>
                            </div>
                            <div className="progress" aria-hidden="true">
                              <div
                                className="progress-fill"
                                style={{
                                  width: `${Math.max(pct, 2)}%`,
                                  background: status.bar,
                                }}
                              />
                            </div>
                          </div>

                          <div className="plan-side">
                            <span
                              className="badge"
                              style={{ background: status.tint, color: status.color }}
                            >
                              {status.label}
                            </span>
                            <span className="plan-left num">
                              {item.remaining >= 0
                                ? `${formatINR(item.remaining)} left`
                                : `${formatINR(-item.remaining)} over`}
                            </span>
                          </div>

                          <div className="tx-actions">
                            <button
                              type="button"
                              className="btn-icon"
                              onClick={() => {
                                setEditingCategory(item.category)
                                setEditAmount(String(item.planned))
                              }}
                              aria-label={`Edit the ${item.category} plan`}
                            >
                              <Pencil size={16} />
                            </button>
                            <button
                              type="button"
                              className="btn-icon danger"
                              onClick={() => setPendingDelete(item)}
                              aria-label={`Remove the ${item.category} plan`}
                            >
                              <Trash2 size={16} />
                            </button>
                          </div>
                        </>
                      )}
                    </div>
                  )
                })}
              </section>
            </>
          )}

          {items.length === 0 && (
            <div className="card" style={{ marginBottom: 20 }}>
              <EmptyState
                icon={Target}
                title="No plans yet"
                actions={
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => {
                      const first = unplanned[0]?.category || categories[0]
                      if (first) chooseCategory(first)
                      document.getElementById('plan-category')?.focus()
                    }}
                  >
                    <Plus size={16} /> Set your first plan
                  </button>
                }
              >
                Pick a category above — Food and Transport are a good start — and give it a monthly
                amount. Budget Buddy then shows plan vs reality as the month goes on.
              </EmptyState>
            </div>
          )}

          {unplanned.length > 0 && (
            <section className="card">
              <div className="card-head">
                <div>
                  <div className="card-title">Spending with no plan yet</div>
                  <div className="card-sub">This month, these categories have records but no plan</div>
                </div>
              </div>
              <div className="chips">
                {unplanned.map((entry) => (
                  <button
                    key={entry.category}
                    type="button"
                    className="chip"
                    onClick={() => {
                      chooseCategory(entry.category)
                      document.getElementById('plan-category')?.focus()
                    }}
                  >
                    {entry.category} · {formatINR(entry.spent)} spent — set a plan
                  </button>
                ))}
              </div>
            </section>
          )}
        </>
      )}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Remove this plan?"
        message={
          pendingDelete
            ? `The ${pendingDelete.category} plan (${formatINR(pendingDelete.planned)} a month) will be removed. Your recorded expenses are not touched.`
            : ''
        }
        confirmLabel="Remove plan"
        danger
        busy={deleting}
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  )
}
