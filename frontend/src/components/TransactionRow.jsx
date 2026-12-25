import { categoryMeta } from '../theme'
import { formatDay, formatINR } from '../utils/format'

export default function TransactionRow({ tx, actions }) {
  const meta = categoryMeta(tx.category)
  const Icon = meta.icon
  return (
    <div className="tx-row">
      <span className="tx-icon" style={{ background: meta.tint, color: meta.color }}>
        <Icon size={18} />
      </span>
      <div className="tx-main">
        <div className="tx-desc">{tx.description}</div>
        <div className="tx-meta">
          <span>{tx.category}</span>
          <i className="tx-dot" />
          <span>{formatDay(tx.occurred_on)}</span>
          {tx.source === 'demo' && (
            <>
              <i className="tx-dot" />
              <span>demo</span>
            </>
          )}
        </div>
      </div>
      <span className="tx-amount num">{formatINR(tx.amount)}</span>
      {actions && <div className="tx-actions">{actions}</div>}
    </div>
  )
}
