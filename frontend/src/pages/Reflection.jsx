import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  BookOpen,
  Lightbulb,
  Plus,
  RefreshCw,
  Repeat,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import { api } from '../services/api'
import ReflectionCard from '../components/ReflectionCard'
import MoneyNav from '../components/MoneyNav'
import { categoryMeta, INSIGHT_META } from '../theme'
import { formatINR } from '../utils/format'

const OPPORTUNITY_STYLE = { color: '#4a4196', tint: '#EDEAFB' }

export default function Reflection() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setData(await api.reflection())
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
  const frequent = data?.most_frequent
  const frequentMeta = frequent ? categoryMeta(frequent.category) : null
  const changeMeta = INSIGHT_META.change
  const repeatMeta = INSIGHT_META.recurring
  const positiveMeta = INSIGHT_META.positive

  const opportunityAction =
    data?.opportunity?.action === 'whatif'
      ? { to: '/whatif', label: 'Try it in the What-If simulator' }
      : data?.opportunity?.action === 'plan'
        ? { to: '/plan', label: 'Set or review your plan' }
        : null

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Weekly reflection</p>
          <h1>Your week, reflected</h1>
          <p className="sub">
            Five things to look at: what you spent most often, what changed, what repeats, one
            positive note and one practical opportunity.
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
          <div className="skeleton" style={{ height: 170, borderRadius: 22, marginBottom: 16 }} />
          <div className="skeleton" style={{ height: 170, borderRadius: 22 }} />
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
                {change === null
                  ? '—'
                  : `${change > 0 ? '+' : change < 0 ? '−' : ''}${Math.abs(change)}%`}
              </div>
            </div>
          </div>

          {data.limited_data && (
            <div className="banner banner-info" style={{ marginBottom: 18 }}>
              <BookOpen size={17} />
              <div>
                Based on {data.transaction_count}{' '}
                {data.transaction_count === 1 ? 'record' : 'records'} so far. Your reflection gets
                more useful as you add a few more — treat this week as an early signal.
              </div>
            </div>
          )}

          {data.transaction_count === 0 ? (
            <div className="card">
              <div className="empty">
                <span className="empty-icon">
                  <BookOpen size={26} />
                </span>
                <h3>Nothing to reflect on yet</h3>
                <p>
                  Record two or three expenses and this page fills in: your most frequent category,
                  the biggest change, repeated expenses, a positive note and one opportunity.
                </p>
                <div className="empty-actions">
                  <Link to="/add" className="btn btn-primary">
                    <Plus size={16} /> Add an expense
                  </Link>
                </div>
              </div>
            </div>
          ) : (
            <div className="stack stagger">
              {frequent && frequentMeta && (
                <ReflectionCard
                  icon={frequentMeta.icon}
                  label="Most frequent"
                  color={frequentMeta.color}
                  tint={frequentMeta.tint}
                  title={`${frequent.category} was your most frequent category`}
                  detail={`You recorded ${frequent.count} ${frequent.category} ${
                    frequent.count === 1 ? 'expense' : 'expenses'
                  } this week — ${formatINR(frequent.amount)}, about ${Math.round(
                    frequent.share * 100,
                  )}% of the week's spending.`}
                  evidence={frequent.evidence}
                />
              )}

              {data.biggest_change && (
                <ReflectionCard
                  icon={TrendingUp}
                  label="Biggest change"
                  color={changeMeta.color}
                  tint={changeMeta.tint}
                  title={data.biggest_change.title}
                  detail={data.biggest_change.detail}
                  evidence={data.biggest_change.evidence}
                />
              )}

              {(data.repeated || []).map((insight) => (
                <ReflectionCard
                  key={insight.id}
                  icon={Repeat}
                  label="Repeated expense"
                  color={repeatMeta.color}
                  tint={repeatMeta.tint}
                  title={insight.title}
                  detail={insight.detail}
                  evidence={insight.evidence}
                />
              ))}

              {data.positive && (
                <ReflectionCard
                  icon={Sparkles}
                  label="Positive observation"
                  color={positiveMeta.color}
                  tint={positiveMeta.tint}
                  title={data.positive.title}
                  detail={data.positive.detail}
                  evidence={data.positive.evidence}
                />
              )}

              <ReflectionCard
                icon={Lightbulb}
                label="One opportunity"
                color={OPPORTUNITY_STYLE.color}
                tint={OPPORTUNITY_STYLE.tint}
                title={data.opportunity.title}
                detail={data.opportunity.detail}
                action={opportunityAction}
              />
            </div>
          )}

          <p className="card-sub" style={{ marginTop: 20, maxWidth: '70ch' }}>
            Every figure here is calculated in Python from your recorded transactions. Recorded
            expenses may be incomplete, so read this as a picture of what you logged — and the
            opportunity is a suggestion, not advice.
          </p>
        </>
      )}
    </div>
  )
}
