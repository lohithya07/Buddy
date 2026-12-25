import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, Pencil, Plus, ReceiptText, Search, Trash2, X } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../components/Toast'
import TransactionRow from '../components/TransactionRow'
import ConfirmDialog from '../components/Modal'
import EmptyState from '../components/EmptyState'
import { dayHeading, formatDay, formatINR, todayISO } from '../utils/format'

const LIMIT = 100

export default function Transactions() {
  const [categories, setCategories] = useState([])
  const [items, setItems] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')
  const [category, setCategory] = useState('')
  const [search, setSearch] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [draft, setDraft] = useState(null)
  const [savingEdit, setSavingEdit] = useState(false)
  const [pendingDelete, setPendingDelete] = useState(null)
  const [deleting, setDeleting] = useState(false)
  const { push } = useToast()

  useEffect(() => {
    api
      .categories()
      .then((list) => setCategories(list.map((c) => c.name)))
      .catch(() => {})
  }, [])

  // Debounce the search box so we don't fire a request per keystroke.
  useEffect(() => {
    const timer = window.setTimeout(() => setAppliedSearch(search.trim()), 300)
    return () => window.clearTimeout(timer)
  }, [search])

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await api.listTransactions({
        limit: LIMIT,
        category: category || undefined,
        search: appliedSearch || undefined,
      })
      setItems(data.items)
      setTotal(data.total)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [category, appliedSearch])

  useEffect(() => {
    load()
  }, [load])

  const loadMore = async () => {
    setLoadingMore(true)
    try {
      const data = await api.listTransactions({
        limit: LIMIT,
        offset: items.length,
        category: category || undefined,
        search: appliedSearch || undefined,
      })
      setItems((list) => [...list, ...data.items])
      setTotal(data.total)
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setLoadingMore(false)
    }
  }

  const startEdit = (tx) => {
    setEditingId(tx.id)
    setDraft({
      description: tx.description,
      amount: String(tx.amount),
      category: tx.category,
      occurred_on: tx.occurred_on,
    })
  }

  const cancelEdit = () => {
    setEditingId(null)
    setDraft(null)
  }

  const saveEdit = async () => {
    const amount = Number(draft.amount)
    if (!draft.description.trim() || !(amount > 0)) {
      push('Add a description and an amount above zero.', { error: true })
      return
    }
    setSavingEdit(true)
    try {
      await api.updateTransaction(editingId, {
        description: draft.description.trim(),
        amount,
        category: draft.category,
        occurred_on: draft.occurred_on,
      })
      push('Expense updated')
      cancelEdit()
      await load()
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setSavingEdit(false)
    }
  }

  const confirmDelete = async () => {
    if (!pendingDelete) return
    setDeleting(true)
    try {
      await api.deleteTransaction(pendingDelete.id)
      push(`Deleted “${pendingDelete.description}”`)
      setPendingDelete(null)
      await load()
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setDeleting(false)
    }
  }

  const groups = useMemo(() => {
    const map = new Map()
    for (const tx of items) {
      if (!map.has(tx.occurred_on)) map.set(tx.occurred_on, [])
      map.get(tx.occurred_on).push(tx)
    }
    return Array.from(map.entries())
  }, [items])

  const shownTotal = useMemo(() => items.reduce((sum, tx) => sum + tx.amount, 0), [items])
  const hasFilters = Boolean(category || appliedSearch)

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Your records</p>
          <h1>Expenses</h1>
          <p className="sub">
            Every expense you have recorded. Correct or remove anything that looks wrong.
          </p>
        </div>
        <div className="page-actions">
          <Link to="/add" className="btn btn-primary">
            <Plus size={17} /> Add expense
          </Link>
        </div>
      </header>

      <section className="card" style={{ marginBottom: 20 }}>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: '1 1 240px', minWidth: 200 }}>
            <Search
              size={17}
              style={{
                position: 'absolute',
                left: 12,
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--muted)',
              }}
            />
            <input
              className="input"
              style={{ paddingLeft: 38 }}
              placeholder="Search descriptions…"
              aria-label="Search expenses"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>
          <select
            className="select"
            style={{ flex: '0 1 200px' }}
            aria-label="Filter by category"
            value={category}
            onChange={(event) => setCategory(event.target.value)}
          >
            <option value="">All categories</option>
            {categories.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
          {hasFilters && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                setCategory('')
                setSearch('')
              }}
            >
              <X size={15} /> Clear filters
            </button>
          )}
          <span className="card-sub" style={{ marginLeft: 'auto' }}>
            {total} {total === 1 ? 'record' : 'records'} · {formatINR(shownTotal)} shown
          </span>
        </div>
      </section>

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

      {loading ? (
        <div className="card">
          {[0, 1, 2, 3, 4].map((i) => (
            <div key={i} className="skeleton" style={{ height: 54, marginBottom: 10 }} />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="card">
          <EmptyState
            icon={ReceiptText}
            title={hasFilters ? 'No records match those filters' : 'No expenses recorded yet'}
            actions={
              hasFilters ? (
                <button
                  type="button"
                  className="btn btn-soft"
                  onClick={() => {
                    setCategory('')
                    setSearch('')
                  }}
                >
                  Clear filters
                </button>
              ) : (
                <Link to="/add" className="btn btn-primary">
                  <Plus size={16} /> Add your first expense
                </Link>
              )
            }
          >
            {hasFilters
              ? 'Try a different category or search word.'
              : 'Once you record an expense it shows up here, grouped by day.'}
          </EmptyState>
        </div>
      ) : (
        <section className="card">
          {groups.map(([date, list]) => {
            const dayTotal = list.reduce((sum, tx) => sum + tx.amount, 0)
            return (
              <div key={date} className="day-group">
                <div className="day-head">
                  <h3>{dayHeading(date)}</h3>
                  <span>{formatINR(dayTotal)}</span>
                </div>

                <div className="tx-list">
                  {list.map((tx) =>
                    editingId === tx.id ? (
                      <div className="confirm-item" key={tx.id}>
                        <div className="field">
                          <label className="label" htmlFor={`edit-desc-${tx.id}`}>
                            What
                          </label>
                          <input
                            id={`edit-desc-${tx.id}`}
                            className="input"
                            value={draft.description}
                            onChange={(event) =>
                              setDraft({ ...draft, description: event.target.value })
                            }
                          />
                        </div>
                        <div className="field">
                          <label className="label" htmlFor={`edit-amount-${tx.id}`}>
                            Amount (₹)
                          </label>
                          <input
                            id={`edit-amount-${tx.id}`}
                            className="input input-amount"
                            type="number"
                            inputMode="decimal"
                            min="0"
                            step="0.01"
                            value={draft.amount}
                            onChange={(event) =>
                              setDraft({ ...draft, amount: event.target.value })
                            }
                          />
                        </div>
                        <div className="field">
                          <label className="label" htmlFor={`edit-cat-${tx.id}`}>
                            Category
                          </label>
                          <select
                            id={`edit-cat-${tx.id}`}
                            className="select"
                            value={draft.category}
                            onChange={(event) =>
                              setDraft({ ...draft, category: event.target.value })
                            }
                          >
                            {categories.map((name) => (
                              <option key={name} value={name}>
                                {name}
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="field">
                          <label className="label" htmlFor={`edit-date-${tx.id}`}>
                            Date
                          </label>
                          <input
                            id={`edit-date-${tx.id}`}
                            className="input"
                            type="date"
                            max={todayISO()}
                            value={draft.occurred_on}
                            onChange={(event) =>
                              setDraft({ ...draft, occurred_on: event.target.value })
                            }
                          />
                        </div>
                        <div style={{ display: 'flex', gap: 6 }}>
                          <button
                            type="button"
                            className="btn btn-lav btn-sm"
                            onClick={saveEdit}
                            disabled={savingEdit}
                          >
                            {savingEdit ? 'Saving…' : 'Save'}
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={cancelEdit}
                            disabled={savingEdit}
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <TransactionRow
                        key={tx.id}
                        tx={tx}
                        actions={
                          <>
                            <button
                              type="button"
                              className="btn-icon"
                              onClick={() => startEdit(tx)}
                              aria-label={`Edit ${tx.description}`}
                            >
                              <Pencil size={16} />
                            </button>
                            <button
                              type="button"
                              className="btn-icon danger"
                              onClick={() => setPendingDelete(tx)}
                              aria-label={`Delete ${tx.description}`}
                            >
                              <Trash2 size={16} />
                            </button>
                          </>
                        }
                      />
                    ),
                  )}
                </div>
              </div>
            )
          })}

          {items.length < total && (
            <div style={{ textAlign: 'center', marginTop: 18 }}>
              <button
                type="button"
                className="btn btn-soft"
                onClick={loadMore}
                disabled={loadingMore}
              >
                {loadingMore ? 'Loading…' : `Load more (${total - items.length} left)`}
              </button>
            </div>
          )}
        </section>
      )}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete this expense?"
        message={
          pendingDelete
            ? `“${pendingDelete.description}” (${formatINR(pendingDelete.amount)}) will be removed from your records. This cannot be undone.`
            : ''
        }
        confirmLabel="Delete"
        danger
        busy={deleting}
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  )
}
