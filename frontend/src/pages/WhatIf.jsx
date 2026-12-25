import { useEffect, useRef, useState } from 'react'
import { AlertCircle, Info, Loader2 } from 'lucide-react'
import { api } from '../services/api'
import MoneyNav from '../components/MoneyNav'
import { formatINR } from '../utils/format'

const WEEK_OPTIONS = [1, 2, 4, 8, 12]

export default function WhatIf() {
  const [categories, setCategories] = useState([])
  const [form, setForm] = useState({ category: 'all', direction: 'less', amount: '50', weeks: 4 })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const seq = useRef(0)

  useEffect(() => {
    api
      .categories()
      .then((list) => setCategories(list.map((c) => c.name)))
      .catch(() => {})
  }, [])

  // Recalculate shortly after any change to the inputs.
  useEffect(() => {
    const amount = Number(form.amount)
    if (form.amount === '' || Number.isNaN(amount) || amount < 0) {
      setResult(null)
      setError('')
      return undefined
    }
    const weeks = Math.min(52, Math.max(1, Math.round(Number(form.weeks) || 1)))
    const change = form.direction === 'less' ? -amount : amount
    const id = ++seq.current
    const timer = window.setTimeout(async () => {
      setLoading(true)
      setError('')
      try {
        const data = await api.whatIf({ category: form.category, change_per_week: change, weeks })
        if (id === seq.current) setResult(data)
      } catch (err) {
        if (id === seq.current) {
          setError(err.message)
          setResult(null)
        }
      } finally {
        if (id === seq.current) setLoading(false)
      }
    }, 300)
    return () => window.clearTimeout(timer)
  }, [form])

  const scopeLabel = form.category === 'all' ? 'all spending' : form.category
  const weeks = Math.min(52, Math.max(1, Math.round(Number(form.weeks) || 1)))

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">What-If simulator</p>
          <h1>What if I changed one habit?</h1>
          <p className="sub">
            A simple calculation on your own recorded numbers — clearly hypothetical, never a
            prediction and never a promise.
          </p>
        </div>
      </header>

      <MoneyNav />

      <div className="grid-2">
        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Your what-if</div>
              <div className="card-sub">Change one number and see the arithmetic</div>
            </div>
          </div>

          <div className="field">
            <label className="label" htmlFor="wi-category">
              Category
            </label>
            <select
              id="wi-category"
              className="select"
              value={form.category}
              onChange={(event) => setForm({ ...form, category: event.target.value })}
            >
              <option value="all">All spending</option>
              {categories.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          </div>

          <div className="field" style={{ marginTop: 16 }}>
            <span className="label" id="wi-direction-label">
              Each week I would…
            </span>
            <div className="segmented" role="group" aria-labelledby="wi-direction-label">
              <button
                type="button"
                className={`seg-btn${form.direction === 'less' ? ' active' : ''}`}
                aria-pressed={form.direction === 'less'}
                onClick={() => setForm({ ...form, direction: 'less' })}
              >
                Spend less
              </button>
              <button
                type="button"
                className={`seg-btn${form.direction === 'more' ? ' active' : ''}`}
                aria-pressed={form.direction === 'more'}
                onClick={() => setForm({ ...form, direction: 'more' })}
              >
                Spend more
              </button>
            </div>
          </div>

          <div className="field" style={{ marginTop: 16 }}>
            <label className="label" htmlFor="wi-amount">
              Amount per week (₹)
            </label>
            <input
              id="wi-amount"
              className="input input-amount"
              type="number"
              inputMode="decimal"
              min="0"
              step="10"
              value={form.amount}
              onChange={(event) => setForm({ ...form, amount: event.target.value })}
            />
          </div>

          <div className="field" style={{ marginTop: 16 }}>
            <span className="label">Over how many weeks?</span>
            <div className="chips">
              {WEEK_OPTIONS.map((option) => (
                <button
                  key={option}
                  type="button"
                  className={`chip${weeks === option ? ' chip-active' : ''}`}
                  aria-pressed={weeks === option}
                  onClick={() => setForm({ ...form, weeks: option })}
                >
                  {option} {option === 1 ? 'week' : 'weeks'}
                </button>
              ))}
            </div>
            <input
              className="input input-amount"
              style={{ marginTop: 10, maxWidth: 160 }}
              type="number"
              inputMode="numeric"
              min="1"
              max="52"
              aria-label="Number of weeks (1 to 52)"
              value={form.weeks}
              onChange={(event) => setForm({ ...form, weeks: event.target.value })}
            />
            <span className="card-sub">1 to 52 weeks</span>
          </div>
        </section>

        <section className="card whatif-result" aria-live="polite">
          {error && (
            <div className="banner banner-error" role="alert">
              <AlertCircle size={17} />
              <div>{error}</div>
            </div>
          )}

          {!error && !result && (
            <p className="card-sub">
              Enter an amount per week to see what the arithmetic says.
            </p>
          )}

          {result && (
            <>
              <div className="stat-label">
                Hypothetical result · {result.weeks} {result.weeks === 1 ? 'week' : 'weeks'} ·{' '}
                {scopeLabel}
                {loading && (
                  <Loader2 size={13} className="spin" style={{ marginLeft: 8, verticalAlign: -2 }} />
                )}
              </div>
              <div className="whatif-big num">
                {result.difference === 0
                  ? 'No difference'
                  : `${formatINR(Math.abs(result.difference))} ${result.difference < 0 ? 'less' : 'more'}`}
              </div>
              <p className="card-sub" style={{ marginBottom: 18 }}>
                if you {form.direction === 'less' ? 'spent less' : 'spent more'} by{' '}
                {formatINR(Math.abs(result.change_per_week))} a week on {scopeLabel}
              </p>

              <div className="whatif-bars">
                <div className="whatif-bar-row">
                  <span>Now · {formatINR(result.baseline_weekly)} a week</span>
                  <div className="whatif-bar">
                    <i style={{ width: '100%' }} />
                  </div>
                  <strong className="num">{formatINR(result.baseline_total)}</strong>
                </div>
                <div className="whatif-bar-row">
                  <span>With the change · {formatINR(result.projected_weekly)} a week</span>
                  <div className="whatif-bar">
                    <i
                      className={result.difference <= 0 ? 'alt' : 'up'}
                      style={{
                        width: `${Math.max(
                          4,
                          (result.projected_total /
                            Math.max(result.baseline_total, result.projected_total, 1)) *
                            100,
                        )}%`,
                      }}
                    />
                  </div>
                  <strong className="num">{formatINR(result.projected_total)}</strong>
                </div>
              </div>

              <dl className="whatif-facts">
                <div>
                  <dt>
                    Your average weekly {scopeLabel} over the last {result.basis.days}{' '}
                    {result.basis.days === 1 ? 'day' : 'days'}
                  </dt>
                  <dd className="num">{formatINR(result.baseline_weekly)}</dd>
                </div>
                <div>
                  <dt>Over {result.weeks} {result.weeks === 1 ? 'week' : 'weeks'} without the change</dt>
                  <dd className="num">{formatINR(result.baseline_total)}</dd>
                </div>
                <div>
                  <dt>Over {result.weeks} {result.weeks === 1 ? 'week' : 'weeks'} with the change</dt>
                  <dd className="num">{formatINR(result.projected_total)}</dd>
                </div>
              </dl>

              {result.capped && (
                <div className="banner banner-warn" style={{ marginBottom: 12 }}>
                  A change that big would push weekly spending below zero, so the calculation stops
                  at ₹0 a week.
                </div>
              )}

              <div className="banner banner-info">
                <Info size={16} />
                <div>{result.disclaimer}</div>
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  )
}
