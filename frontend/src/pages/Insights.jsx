import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, Info, Plus, RefreshCw, Sparkles } from 'lucide-react'
import { api } from '../services/api'
import InsightCard from '../components/InsightCard'
import MoneyNav from '../components/MoneyNav'
import { formatINR } from '../utils/format'

export default function Insights() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setData(await api.insights())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const week = data?.week
  const change = week?.change_pct

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Money Mirror</p>
          <h1>What your records say</h1>
          <p className="sub">
            Patterns, changes and one positive note — each one backed by the transactions behind
            it.
          </p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn btn-soft" onClick={load} disabled={loading}>
            <RefreshCw size={16} /> Refresh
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

      {loading && !data && (
        <>
          <div className="skeleton" style={{ height: 96, borderRadius: 22, marginBottom: 20 }} />
          <div className="skeleton" style={{ height: 180, borderRadius: 22, marginBottom: 16 }} />
          <div className="skeleton" style={{ height: 180, borderRadius: 22 }} />
        </>
      )}

      {data && (
        <>
          <div className="week-strip">
            <div className="week-cell">
              <div className="stat-label">This week</div>
              <div className="stat-value num">{formatINR(week.total)}</div>
            </div>
            <div className="week-cell">
              <div className="stat-label">Last week</div>
              <div className="stat-value num">{formatINR(week.previous_total)}</div>
            </div>
            <div className="week-cell">
              <div className="stat-label">Change</div>
              <div className="stat-value num">
                {change === null ? '—' : `${change > 0 ? '+' : change < 0 ? '−' : ''}${Math.abs(change)}%`}
              </div>
            </div>
          </div>

          {data.limited_data && (
            <div className="banner banner-info" style={{ marginBottom: 18 }}>
              <Info size={17} />
              <div>
                Based on {data.transaction_count}{' '}
                {data.transaction_count === 1 ? 'record' : 'records'} so far. Insights get more
                reliable as you add a few more — treat these as early signals.
              </div>
            </div>
          )}

          <div className="stack stagger">
            {data.insights.map((insight) => (
              <InsightCard key={insight.id} insight={insight} />
            ))}
          </div>

          {data.transaction_count === 0 ? (
            <div className="card" style={{ marginTop: 20 }}>
              <div className="empty">
                <span className="empty-icon">
                  <Sparkles size={26} />
                </span>
                <h3>Nothing to reflect on yet</h3>
                <p>
                  Record two or three expenses and your Money Mirror starts showing patterns,
                  changes and repeated small expenses.
                </p>
                <div className="empty-actions">
                  <Link to="/add" className="btn btn-primary">
                    <Plus size={16} /> Add an expense
                  </Link>
                </div>
              </div>
            </div>
          ) : null}

          <p className="card-sub" style={{ marginTop: 20, maxWidth: '70ch' }}>
            Every figure on this page is calculated in Python from your recorded transactions — no
            language model writes a number. Recorded expenses may be incomplete, so read the
            numbers as a picture of what you logged.
          </p>
        </>
      )}
    </div>
  )
}
