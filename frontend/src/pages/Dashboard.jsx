import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  CalendarDays,
  CalendarRange,
  Plus,
  RefreshCw,
  Sparkles,
  TrendingDown,
  TrendingUp,
  Wallet,
} from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../components/Toast'
import SpendChart from '../components/SpendChart'
import CategoryBreakdown from '../components/CategoryBreakdown'
import TransactionRow from '../components/TransactionRow'
import EmptyState from '../components/EmptyState'
import { INSIGHT_META } from '../theme'
import { formatDay, formatINR, greeting, todayLabel } from '../utils/format'

function WeekDelta({ week }) {
  if (week.change_pct === null) {
    return (
      <span className="hero-delta flat">
        <Sparkles size={15} /> No records last week to compare with
      </span>
    )
  }
  const up = week.change_pct > 0
  const flat = week.change_pct === 0
  const Icon = up ? TrendingUp : TrendingDown
  return (
    <span className={`hero-delta${flat ? ' flat' : up ? ' up' : ''}`}>
      {!flat && <Icon size={15} />}
      {up ? '+' : flat ? '' : '−'}
      {Math.abs(week.change_pct)}% vs last week ({formatINR(week.previous_total)})
    </span>
  )
}

function DashboardSkeleton() {
  return (
    <>
      <div className="skeleton" style={{ height: 188, borderRadius: 26, marginBottom: 20 }} />
      <div className="stat-grid">
        {[0, 1, 2].map((i) => (
          <div className="skeleton" key={i} style={{ height: 84, borderRadius: 22 }} />
        ))}
      </div>
      <div className="grid-2">
        <div className="skeleton" style={{ height: 320, borderRadius: 22 }} />
        <div className="skeleton" style={{ height: 320, borderRadius: 22 }} />
      </div>
    </>
  )
}

export default function Dashboard() {
  const [summary, setSummary] = useState(null)
  const [insights, setInsights] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [seeding, setSeeding] = useState(false)
  const { push } = useToast()

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [summaryData, insightData] = await Promise.all([api.summary(14), api.insights()])
      setSummary(summaryData)
      setInsights(insightData)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const loadDemo = async () => {
    setSeeding(true)
    try {
      const res = await api.seedDemo()
      push(`Loaded ${res.inserted} sample expenses`)
      await load()
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setSeeding(false)
    }
  }

  const isPristine = summary && summary.totals.all_time === 0
  const topInsight = insights?.insights?.[0]

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">{todayLabel()}</p>
          <h1>{greeting()}</h1>
          <p className="sub">
            Here is where your money went, based on the expenses you have recorded.
          </p>
        </div>
        <div className="page-actions">
          <button
            type="button"
            className="btn btn-soft"
            onClick={load}
            aria-label="Refresh dashboard"
            title="Refresh"
          >
            <RefreshCw size={16} /> Refresh
          </button>
          <Link to="/add" className="btn btn-primary">
            <Plus size={17} /> Add expense
          </Link>
        </div>
      </header>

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

      {loading && !summary && <DashboardSkeleton />}

      {!loading && isPristine && (
        <div className="card">
          <EmptyState
            icon={Wallet}
            title="No expenses recorded yet"
            actions={
              <>
                <Link to="/add" className="btn btn-primary">
                  <Plus size={16} /> Add your first expense
                </Link>
                <button type="button" className="btn btn-soft" onClick={loadDemo} disabled={seeding}>
                  {seeding ? 'Loading…' : 'Load demo data'}
                </button>
              </>
            }
          >
            Type one expense — “I spent ₹50 on breakfast” — or load two weeks of sample data to see
            the dashboard and Money Mirror in action.
          </EmptyState>
        </div>
      )}

      {summary && !isPristine && (
        <>
          <section className="hero">
            <div className="hero-top">
              <div>
                <div className="hero-label">Spent this week · last 7 days</div>
                <div className="hero-number">{formatINR(summary.week.total)}</div>
                <WeekDelta week={summary.week} />
              </div>
              <div className="hero-side">
                <div className="hero-mini">
                  <span>Today</span>
                  <strong>{formatINR(summary.totals.today)}</strong>
                </div>
                <div className="hero-mini">
                  <span>This month</span>
                  <strong>{formatINR(summary.totals.this_month)}</strong>
                </div>
              </div>
            </div>
          </section>

          <div className="stat-grid stagger">
            <div className="card stat-card lift">
              <span className="stat-icon">
                <CalendarDays size={21} />
              </span>
              <div>
                <div className="stat-label">Today</div>
                <div className="stat-value">{formatINR(summary.totals.today)}</div>
              </div>
            </div>
            <div className="card stat-card lift">
              <span className="stat-icon mint">
                <CalendarRange size={21} />
              </span>
              <div>
                <div className="stat-label">This month</div>
                <div className="stat-value">{formatINR(summary.totals.this_month)}</div>
              </div>
            </div>
            <div className="card stat-card lift">
              <span className="stat-icon amber">
                <Wallet size={21} />
              </span>
              <div>
                <div className="stat-label">Total recorded</div>
                <div className="stat-value">{formatINR(summary.totals.all_time)}</div>
              </div>
            </div>
          </div>

          <div className="grid-2">
            <section className="card">
              <div className="card-head">
                <div>
                  <div className="card-title">Spending · last 14 days</div>
                  <div className="card-sub">
                    {formatDay(summary.range.start_date, { relative: false })} –{' '}
                    {formatDay(summary.range.end_date, { relative: false })}
                  </div>
                </div>
                <div className="chart-legend">
                  <span>
                    <i style={{ background: '#8b82d9' }} />
                    Daily
                  </span>
                  <span>
                    <i style={{ background: '#4fc4a2' }} />
                    Today
                  </span>
                </div>
              </div>
              <SpendChart daily={summary.daily} />
            </section>

            <section className="card">
              <div className="card-head">
                <div>
                  <div className="card-title">Where it went</div>
                  <div className="card-sub">Last 14 days by category</div>
                </div>
              </div>
              <CategoryBreakdown categories={summary.by_category} />
            </section>
          </div>

          <div className="grid-2b">
            <section className="card">
              <div className="card-head">
                <div>
                  <div className="card-title">Money Mirror</div>
                  <div className="card-sub">What your records say</div>
                </div>
                <Link to="/insights" className="card-link">
                  See all <ArrowRight size={14} />
                </Link>
              </div>

              {insights?.limited_data && (
                <div className="banner banner-info" style={{ marginBottom: 14 }}>
                  <Sparkles size={16} />
                  <div>
                    Based on {insights.transaction_count}{' '}
                    {insights.transaction_count === 1 ? 'record' : 'records'} so far. A few more
                    and the patterns get clearer.
                  </div>
                </div>
              )}

              {topInsight ? (
                <div className="insight">
                  <div className="insight-top">
                    <span
                      className="badge"
                      style={{
                        background: (INSIGHT_META[topInsight.type] || INSIGHT_META.empty).tint,
                        color: (INSIGHT_META[topInsight.type] || INSIGHT_META.empty).color,
                      }}
                    >
                      {(INSIGHT_META[topInsight.type] || INSIGHT_META.empty).label}
                    </span>
                  </div>
                  <h3 className="insight-title">{topInsight.title}</h3>
                  <p className="insight-detail">{topInsight.detail}</p>
                </div>
              ) : (
                <p className="card-sub">No insights yet.</p>
              )}
            </section>

            <section className="card">
              <div className="card-head">
                <div>
                  <div className="card-title">Recent expenses</div>
                  <div className="card-sub">Your last {summary.recent.length} records</div>
                </div>
                <Link to="/transactions" className="card-link">
                  All records <ArrowRight size={14} />
                </Link>
              </div>
              <div className="tx-list">
                {summary.recent.map((tx) => (
                  <TransactionRow key={tx.id} tx={tx} />
                ))}
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  )
}
