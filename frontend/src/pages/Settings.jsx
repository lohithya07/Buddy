import { useCallback, useEffect, useState } from 'react'
import {
  Check,
  Database,
  Languages,
  Server,
  ShieldCheck,
  Trash2,
  User,
  Wallet,
} from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../components/Toast'
import ConfirmDialog from '../components/Modal'
import { buildStamp } from '../utils/format'

export default function Settings() {
  const [health, setHealth] = useState(null)
  const [count, setCount] = useState(null)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const { push } = useToast()

  const load = useCallback(async () => {
    try {
      const [healthData, list] = await Promise.all([
        api.health(),
        api.listTransactions({ limit: 1 }),
      ])
      setHealth(healthData)
      setCount(list.total)
    } catch {
      // The cards below simply show what is known; the dashboard surfaces outages.
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const clearAll = async () => {
    setBusy(true)
    try {
      const res = await api.clearTransactions()
      push(`Cleared ${res.deleted} ${res.deleted === 1 ? 'record' : 'records'}`)
      setConfirmOpen(false)
      setCount(0)
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setBusy(false)
    }
  }

  const ai = health?.ai

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Settings</p>
          <h1>Your space, your rules</h1>
          <p className="sub">What Budget Buddy uses, what it stores, and how to clear it.</p>
        </div>
      </header>

      <div className="stack">
        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">AI status</div>
              <div className="card-sub">Which parser understands your sentences</div>
            </div>
            <span className={`badge ${ai?.configured ? 'badge-mint' : 'badge-amber'}`}>
              {ai ? (ai.configured ? 'Sarvam AI connected' : 'Offline parser') : 'Checking…'}
            </span>
          </div>

          <div className="setting-row">
            <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
              <Server size={18} style={{ color: 'var(--lavender-2)', marginTop: 2 }} />
              <div>
                <h4>Text parsing</h4>
                <p>
                  {ai?.configured
                    ? `Sarvam ${ai.chat_model} reads your sentence and returns structured expenses. Every amount and category is checked on the backend, then you confirm before saving.`
                    : 'No SARVAM_API_KEY is set, so the built-in offline rule parser handles your sentences. Add the key to backend/.env and restart the backend to switch to Sarvam.'}
                </p>
              </div>
            </div>
            {ai?.configured && <span className="badge badge-grey">{ai.chat_model}</span>}
          </div>

          <div className="setting-row">
            <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
              <Wallet size={18} style={{ color: 'var(--lavender-2)', marginTop: 2 }} />
              <div>
                <h4>Voice input</h4>
                <p>
                  {ai?.configured
                    ? `Recordings go to Sarvam ${ai.stt_model} for speech-to-text. A short clip (up to 30 seconds) works best.`
                    : 'Voice recording needs a Sarvam API key. Until one is added, the Record voice button will explain what is missing.'}
                </p>
              </div>
            </div>
            {ai?.configured && <span className="badge badge-grey">{ai.stt_model}</span>}
          </div>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Language</div>
              <div className="card-sub">The interface language</div>
            </div>
            <Languages size={18} style={{ color: 'var(--muted)' }} />
          </div>
          <div className="setting-row">
            <div>
              <h4>English</h4>
              <p>Active. Telugu is planned for a later phase — we would rather ship one language well than claim many.</p>
            </div>
            <span className="badge badge-mint">
              <Check size={12} /> Active
            </span>
          </div>
          <div className="setting-row">
            <div>
              <h4>తెలుగు (Telugu)</h4>
              <p>Not available yet.</p>
            </div>
            <span className="badge badge-grey">Coming later</span>
          </div>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Your data</div>
              <div className="card-sub">Everything lives in a local SQLite file on your machine</div>
            </div>
            <Database size={18} style={{ color: 'var(--muted)' }} />
          </div>

          <div className="setting-row">
            <div>
              <h4>
                {count === null ? 'Reading…' : `${count} ${count === 1 ? 'record' : 'records'} stored`}
              </h4>
              <p>
                Clearing removes every recorded expense and cannot be undone. Your savings goals
                and monthly plans are kept.
              </p>
            </div>
            <button
              type="button"
              className="btn btn-danger"
              onClick={() => setConfirmOpen(true)}
              disabled={count === 0}
            >
              <Trash2 size={16} /> Clear all transactions
            </button>
          </div>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Privacy</div>
              <div className="card-sub">How Budget Buddy handles what you tell it</div>
            </div>
            <ShieldCheck size={18} style={{ color: 'var(--muted)' }} />
          </div>
          <ul className="privacy-list">
            <li>
              <Check size={15} />
              <span>No bank credentials, card numbers or payment details are ever asked for.</span>
            </li>
            <li>
              <Check size={15} />
              <span>
                Your Sarvam API key stays in backend/.env on the server and is never sent to the
                browser.
              </span>
            </li>
            <li>
              <Check size={15} />
              <span>
                When AI parsing is on, the sentence you type (not your transaction history) is sent
                to Sarvam to extract the expense. Totals and insights are always calculated locally.
              </span>
            </li>
            <li>
              <Check size={15} />
              <span>
                This is a single-user local build. Before any public multi-user release it needs
                proper sign-in and access control.
              </span>
            </li>
            <li>
              <Check size={15} />
              <span>
                Demo data is synthetic. Your real records are never used in the demo.
              </span>
            </li>
          </ul>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">About</div>
              <div className="card-sub">Budget Buddy · Don&rsquo;t just track money. Understand it.</div>
            </div>
            <User size={18} style={{ color: 'var(--muted)' }} />
          </div>
          <div className="setting-row">
            <div>
              <h4>Version</h4>
              <p>API {health?.version || '—'} · phase 1–5 build</p>
            </div>
            <span className="badge badge-grey">build {buildStamp()}</span>
          </div>
        </section>
      </div>

      <ConfirmDialog
        open={confirmOpen}
        title="Clear all transactions?"
        message={`This permanently deletes ${count ?? 0} recorded ${count === 1 ? 'expense' : 'expenses'}. It cannot be undone.`}
        confirmLabel="Clear everything"
        danger
        busy={busy}
        onConfirm={clearAll}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  )
}
