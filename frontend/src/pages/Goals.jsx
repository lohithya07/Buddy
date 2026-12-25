import { useCallback, useEffect, useState } from 'react'
import { AlertCircle, Check, Pencil, PiggyBank, Plus, Trash2 } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../components/Toast'
import ConfirmDialog from '../components/Modal'
import EmptyState from '../components/EmptyState'
import MoneyNav from '../components/MoneyNav'
import { formatFullDate, formatINR, todayISO } from '../utils/format'

const emptyForm = () => ({ name: '', target: '', target_date: '' })

export default function Goals() {
  const [goals, setGoals] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const [addOpenId, setAddOpenId] = useState(null)
  const [addAmount, setAddAmount] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [editDraft, setEditDraft] = useState(null)
  const [busyId, setBusyId] = useState(null)
  const [pendingDelete, setPendingDelete] = useState(null)
  const [deleting, setDeleting] = useState(false)

  const { push } = useToast()

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setGoals(await api.goals())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const replaceGoal = (updated) => {
    setGoals((list) => list.map((g) => (g.id === updated.id ? updated : g)))
  }

  const createGoal = async (event) => {
    event.preventDefault()
    const target = Number(form.target)
    if (!form.name.trim() || !(target > 0)) {
      push('Give the goal a name and a target above zero.', { error: true })
      return
    }
    setSaving(true)
    try {
      const body = { name: form.name.trim(), target }
      if (form.target_date) body.target_date = form.target_date
      const created = await api.createGoal(body)
      setGoals((list) => [created, ...list])
      setForm(emptyForm())
      setFormOpen(false)
      push(`Goal “${created.name}” created`)
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setSaving(false)
    }
  }

  const contribute = async (goal) => {
    const amount = Number(addAmount)
    if (!(amount > 0)) {
      push('Enter an amount above zero.', { error: true })
      return
    }
    setBusyId(goal.id)
    try {
      const updated = await api.contributeToGoal(goal.id, amount)
      replaceGoal(updated)
      setAddOpenId(null)
      setAddAmount('')
      push(
        updated.achieved
          ? `“${updated.name}” reached — ${formatINR(updated.saved)} saved`
          : `Added ${formatINR(amount)} to “${updated.name}”`,
      )
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setBusyId(null)
    }
  }

  const startEdit = (goal) => {
    setEditingId(goal.id)
    setEditDraft({
      name: goal.name,
      target: String(goal.target),
      target_date: goal.target_date || '',
    })
    setAddOpenId(null)
  }

  const saveEdit = async (goal) => {
    const target = Number(editDraft.target)
    if (!editDraft.name.trim() || !(target > 0)) {
      push('Give the goal a name and a target above zero.', { error: true })
      return
    }
    setBusyId(goal.id)
    try {
      const patch = { name: editDraft.name.trim(), target }
      const newDate = editDraft.target_date || null
      if (newDate !== (goal.target_date || null)) patch.target_date = newDate
      const updated = await api.updateGoal(goal.id, patch)
      replaceGoal(updated)
      setEditingId(null)
      setEditDraft(null)
      push('Goal updated')
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setBusyId(null)
    }
  }

  const confirmDelete = async () => {
    if (!pendingDelete) return
    setDeleting(true)
    try {
      await api.deleteGoal(pendingDelete.id)
      setGoals((list) => list.filter((g) => g.id !== pendingDelete.id))
      push(`Deleted goal “${pendingDelete.name}”`)
      setPendingDelete(null)
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Savings goals</p>
          <h1>What you&rsquo;re saving for</h1>
          <p className="sub">
            A simple goal tracker: set a target, add what you&rsquo;ve set aside, and watch the
            progress. No bank connection, no interest, nothing moving on its own.
          </p>
        </div>
        <div className="page-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => setFormOpen((open) => !open)}
          >
            <Plus size={17} /> New goal
          </button>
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

      {formOpen && (
        <section className="card" style={{ marginBottom: 20 }}>
          <div className="card-head">
            <div>
              <div className="card-title">New goal</div>
              <div className="card-sub">Give it a name and a target amount in rupees.</div>
            </div>
          </div>
          <form onSubmit={createGoal}>
            <div className="confirm-item" style={{ borderBottom: 'none', paddingTop: 0 }}>
              <div className="field">
                <label className="label" htmlFor="goal-name">
                  Goal
                </label>
                <input
                  id="goal-name"
                  className="input"
                  placeholder="e.g. New phone, Trip, Emergency fund"
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  autoFocus
                />
              </div>
              <div className="field">
                <label className="label" htmlFor="goal-target">
                  Target (₹)
                </label>
                <input
                  id="goal-target"
                  className="input input-amount"
                  type="number"
                  inputMode="decimal"
                  min="0"
                  step="1"
                  placeholder="2000"
                  value={form.target}
                  onChange={(event) => setForm({ ...form, target: event.target.value })}
                />
              </div>
              <div className="field">
                <label className="label" htmlFor="goal-date">
                  Target date (optional)
                </label>
                <input
                  id="goal-date"
                  className="input"
                  type="date"
                  min={todayISO()}
                  value={form.target_date}
                  onChange={(event) => setForm({ ...form, target_date: event.target.value })}
                />
              </div>
              <span />
              <span />
            </div>
            <div className="confirm-foot">
              <span className="confirm-total">Saved progress starts at ₹0</span>
              <div style={{ display: 'flex', gap: 10 }}>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => {
                    setFormOpen(false)
                    setForm(emptyForm())
                  }}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-lav" disabled={saving}>
                  <Check size={16} /> {saving ? 'Creating…' : 'Create goal'}
                </button>
              </div>
            </div>
          </form>
        </section>
      )}

      {loading && goals.length === 0 && (
        <div className="grid-2b">
          {[0, 1].map((i) => (
            <div key={i} className="skeleton" style={{ height: 190, borderRadius: 22 }} />
          ))}
        </div>
      )}

      {!loading && goals.length === 0 && !error && (
        <div className="card">
          <EmptyState
            icon={PiggyBank}
            title="No goals yet"
            actions={
              <button type="button" className="btn btn-primary" onClick={() => setFormOpen(true)}>
                <Plus size={16} /> Create your first goal
              </button>
            }
          >
            A goal is something you are setting money aside for — a new phone, a trip, an emergency
            fund. Add a target and record your progress as you go.
          </EmptyState>
        </div>
      )}

      {goals.length > 0 && (
        <div className="grid-2b stagger">
          {goals.map((goal) => (
            <article className="card goal-card" key={goal.id}>
              {editingId === goal.id ? (
                <div className="goal-edit">
                  <div className="field">
                    <label className="label" htmlFor={`goal-edit-name-${goal.id}`}>
                      Goal
                    </label>
                    <input
                      id={`goal-edit-name-${goal.id}`}
                      className="input"
                      value={editDraft.name}
                      onChange={(event) =>
                        setEditDraft({ ...editDraft, name: event.target.value })
                      }
                    />
                  </div>
                  <div className="goal-edit-row">
                    <div className="field">
                      <label className="label" htmlFor={`goal-edit-target-${goal.id}`}>
                        Target (₹)
                      </label>
                      <input
                        id={`goal-edit-target-${goal.id}`}
                        className="input input-amount"
                        type="number"
                        inputMode="decimal"
                        min="0"
                        step="1"
                        value={editDraft.target}
                        onChange={(event) =>
                          setEditDraft({ ...editDraft, target: event.target.value })
                        }
                      />
                    </div>
                    <div className="field">
                      <label className="label" htmlFor={`goal-edit-date-${goal.id}`}>
                        Target date
                      </label>
                      <input
                        id={`goal-edit-date-${goal.id}`}
                        className="input"
                        type="date"
                        min={todayISO()}
                        value={editDraft.target_date}
                        onChange={(event) =>
                          setEditDraft({ ...editDraft, target_date: event.target.value })
                        }
                      />
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 10, marginTop: 14 }}>
                    <button
                      type="button"
                      className="btn btn-lav btn-sm"
                      onClick={() => saveEdit(goal)}
                      disabled={busyId === goal.id}
                    >
                      {busyId === goal.id ? 'Saving…' : 'Save changes'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => {
                        setEditingId(null)
                        setEditDraft(null)
                      }}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div className="goal-top">
                    <span className="goal-icon">
                      <PiggyBank size={20} />
                    </span>
                    <div className="goal-title-wrap">
                      <h3>{goal.name}</h3>
                      <p className="card-sub">
                        {goal.target_date
                          ? `Target date · ${formatFullDate(goal.target_date)}`
                          : 'No target date'}
                      </p>
                    </div>
                    {goal.achieved ? (
                      <span className="badge badge-mint">
                        <Check size={12} /> Reached
                      </span>
                    ) : (
                      <span className="badge badge-lav">{goal.progress_pct}%</span>
                    )}
                  </div>

                  <div className="goal-amounts">
                    <strong className="num">{formatINR(goal.saved)}</strong>
                    <span> of {formatINR(goal.target)}</span>
                  </div>
                  <div className="progress" aria-hidden="true">
                    <div
                      className="progress-fill"
                      style={{ width: `${Math.max(goal.progress_pct, 2)}%` }}
                    />
                  </div>

                  <div className="goal-foot">
                    <span className="card-sub">
                      {goal.achieved
                        ? 'Goal reached — anything more is a bonus'
                        : `${formatINR(goal.remaining)} to go`}
                    </span>
                    <div className="goal-actions">
                      <button
                        type="button"
                        className="btn btn-soft btn-sm"
                        onClick={() => {
                          setAddOpenId(addOpenId === goal.id ? null : goal.id)
                          setAddAmount('')
                          setEditingId(null)
                        }}
                      >
                        <Plus size={14} /> Add savings
                      </button>
                      <button
                        type="button"
                        className="btn-icon"
                        onClick={() => startEdit(goal)}
                        aria-label={`Edit ${goal.name}`}
                      >
                        <Pencil size={16} />
                      </button>
                      <button
                        type="button"
                        className="btn-icon danger"
                        onClick={() => setPendingDelete(goal)}
                        aria-label={`Delete ${goal.name}`}
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </div>

                  {addOpenId === goal.id && (
                    <div className="goal-inline">
                      <input
                        className="input input-amount"
                        type="number"
                        inputMode="decimal"
                        min="0"
                        step="1"
                        placeholder="Amount (₹)"
                        aria-label={`Amount to add to ${goal.name}`}
                        value={addAmount}
                        onChange={(event) => setAddAmount(event.target.value)}
                        onKeyDown={(event) => {
                          if (event.key === 'Enter') contribute(goal)
                        }}
                        autoFocus
                      />
                      <button
                        type="button"
                        className="btn btn-lav btn-sm"
                        onClick={() => contribute(goal)}
                        disabled={busyId === goal.id}
                      >
                        {busyId === goal.id ? 'Adding…' : 'Add'}
                      </button>
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => setAddOpenId(null)}
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </>
              )}
            </article>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete this goal?"
        message={
          pendingDelete
            ? `“${pendingDelete.name}” and its recorded progress (${formatINR(pendingDelete.saved)}) will be removed. This cannot be undone.`
            : ''
        }
        confirmLabel="Delete goal"
        danger
        busy={deleting}
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  )
}
