import { useState } from 'react'
import { ChevronDown, ChevronUp, Lightbulb, Repeat, Sparkles, TrendingUp } from 'lucide-react'
import { INSIGHT_META } from '../theme'
import { formatDay, formatINR } from '../utils/format'

const ICONS = { recurring: Repeat, change: TrendingUp, positive: Sparkles, empty: Lightbulb }

export default function InsightCard({ insight, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen)
  const meta = INSIGHT_META[insight.type] || INSIGHT_META.empty
  const Icon = ICONS[insight.type] || Lightbulb
  const evidence = insight.evidence || []

  return (
    <article className="card insight">
      <div className="insight-top">
        <span className="badge" style={{ background: meta.tint, color: meta.color }}>
          <Icon size={13} />
          {meta.label}
        </span>
        {evidence.length > 0 && (
          <span className="card-sub">
            {evidence.length} supporting {evidence.length === 1 ? 'record' : 'records'}
          </span>
        )}
      </div>

      <h3 className="insight-title">{insight.title}</h3>
      <p className="insight-detail">{insight.detail}</p>
      {insight.why_it_matters && <p className="insight-why">{insight.why_it_matters}</p>}

      {evidence.length > 0 && (
        <>
          <button
            type="button"
            className="evidence-toggle"
            onClick={() => setOpen((value) => !value)}
            aria-expanded={open}
          >
            {open ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
            {open ? 'Hide supporting records' : 'Show supporting records'}
          </button>
          {open && (
            <div className="evidence-list">
              {evidence.map((tx) => (
                <div className="evidence-row" key={tx.id}>
                  <strong>{tx.description}</strong>
                  <span>
                    {formatDay(tx.occurred_on, { relative: false })} · {formatINR(tx.amount)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </article>
  )
}
