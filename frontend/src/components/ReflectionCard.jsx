import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, ChevronDown, ChevronUp } from 'lucide-react'
import { formatDay, formatINR } from '../utils/format'

/**
 * One section of the Weekly reflection: a label, a title, the numbers, and the
 * supporting records behind them (plus an optional link to the next step).
 */
export default function ReflectionCard({
  icon: Icon,
  label,
  color = '#8B82D9',
  tint = '#EDEAFB',
  title,
  detail,
  evidence = [],
  action = null,
  defaultOpen = false,
}) {
  const [open, setOpen] = useState(defaultOpen)

  return (
    <article className="card insight">
      <div className="insight-top">
        <span className="badge" style={{ background: tint, color }}>
          {Icon && <Icon size={13} />}
          {label}
        </span>
        {evidence.length > 0 && (
          <span className="card-sub">
            {evidence.length} supporting {evidence.length === 1 ? 'record' : 'records'}
          </span>
        )}
      </div>

      <h3 className="insight-title">{title}</h3>
      <p className="insight-detail">{detail}</p>

      {(evidence.length > 0 || action) && (
        <div className="reflection-actions">
          {evidence.length > 0 && (
            <button
              type="button"
              className="evidence-toggle"
              onClick={() => setOpen((value) => !value)}
              aria-expanded={open}
            >
              {open ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
              {open ? 'Hide supporting records' : 'Show supporting records'}
            </button>
          )}
          {action && (
            <Link to={action.to} className="btn btn-soft btn-sm">
              {action.label} <ArrowRight size={14} />
            </Link>
          )}
        </div>
      )}

      {open && evidence.length > 0 && (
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
    </article>
  )
}
