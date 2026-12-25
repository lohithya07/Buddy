import { categoryMeta } from '../theme'
import { formatINR } from '../utils/format'

export default function CategoryBreakdown({ categories }) {
  if (!categories.length) {
    return <p className="card-sub">No spending recorded in this period yet.</p>
  }
  const max = Math.max(...categories.map((c) => c.amount), 1)

  return (
    <div className="cat-list">
      {categories.map((entry) => {
        const meta = categoryMeta(entry.category)
        const Icon = meta.icon
        return (
          <div className="cat-row" key={entry.category}>
            <span className="cat-icon" style={{ background: meta.tint, color: meta.color }}>
              <Icon size={18} />
            </span>
            <div>
              <div className="cat-name">
                {entry.category}
                <span>
                  {Math.round(entry.share * 100)}% · {entry.count}{' '}
                  {entry.count === 1 ? 'record' : 'records'}
                </span>
              </div>
              <div className="cat-bar">
                <div
                  className="cat-bar-fill"
                  style={{
                    width: `${Math.max(6, (entry.amount / max) * 100)}%`,
                    background: `linear-gradient(90deg, ${meta.color}, ${meta.color}b0)`,
                  }}
                />
              </div>
            </div>
            <span className="cat-amount num">{formatINR(entry.amount)}</span>
          </div>
        )
      })}
    </div>
  )
}
