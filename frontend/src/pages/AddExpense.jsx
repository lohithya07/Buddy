import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  AlertTriangle,
  Check,
  Info,
  Loader2,
  Mic,
  Plus,
  Send,
  Sparkles,
  Square,
  Trash2,
  X,
} from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../components/Toast'
import { formatINR, todayISO } from '../utils/format'

const EXAMPLES = [
  'I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks.',
  '₹120 for lunch at the canteen',
  'Auto 40, xerox 20 and tea 15',
]

let keySeed = 0
const nextKey = () => ++keySeed

function emptyManual() {
  return { description: '', amount: '', category: 'Food', occurred_on: todayISO() }
}

export default function AddExpense() {
  const [categories, setCategories] = useState([])
  const [text, setText] = useState('')
  const [phase, setPhase] = useState('idle') // idle | parsing | confirm | saving | saved
  const [items, setItems] = useState([])
  const [unclear, setUnclear] = useState([])
  const [meta, setMeta] = useState(null) // { source, model, notice }
  const [error, setError] = useState('')
  const [parseFailed, setParseFailed] = useState(false)
  const [inputMode, setInputMode] = useState('text')
  const [recording, setRecording] = useState(false)
  const [transcribing, setTranscribing] = useState(false)
  const [savedCount, setSavedCount] = useState(0)
  const [savedTotal, setSavedTotal] = useState(0)
  const [manualOpen, setManualOpen] = useState(false)
  const [manual, setManual] = useState(emptyManual)
  const [manualBusy, setManualBusy] = useState(false)

  const recorderRef = useRef(null)
  const chunksRef = useRef([])
  const { push } = useToast()

  useEffect(() => {
    api
      .categories()
      .then((list) => setCategories(list.map((c) => c.name)))
      .catch(() => {})
  }, [])

  // Stop the microphone if the user leaves the page mid-recording.
  useEffect(() => {
    return () => {
      const recorder = recorderRef.current
      if (recorder && recorder.state === 'recording') recorder.stop()
      recorder?.stream?.getTracks?.().forEach((track) => track.stop())
    }
  }, [])

  const reset = () => {
    setText('')
    setItems([])
    setUnclear([])
    setMeta(null)
    setError('')
    setParseFailed(false)
    setPhase('idle')
    setInputMode('text')
  }

  const runParse = useCallback(async (source, provider = 'auto', mode = 'text') => {
    const trimmed = (source ?? '').trim()
    if (!trimmed) {
      setError('Tell me what you spent first.')
      return
    }
    setPhase('parsing')
    setError('')
    setParseFailed(false)
    setUnclear([])
    try {
      const res = await api.parse(trimmed, provider)
      setItems(
        (res.items || []).map((item) => ({
          key: nextKey(),
          description: item.description,
          amount: String(item.amount),
          category: item.category,
          occurred_on: todayISO(),
        })),
      )
      setUnclear(res.unclear || [])
      setMeta({ source: res.source, model: res.model, notice: res.notice })
      setInputMode(mode)
      setPhase('confirm')
    } catch (err) {
      setError(err.message)
      setParseFailed(true)
      setPhase('idle')
    }
  }, [])

  const updateItem = (key, field, value) => {
    setItems((list) => list.map((item) => (item.key === key ? { ...item, [field]: value } : item)))
  }

  const removeItem = (key) => {
    setItems((list) => list.filter((item) => item.key !== key))
  }

  const total = items.reduce((sum, item) => sum + (Number(item.amount) || 0), 0)

  const saveItems = async () => {
    if (!items.length) return
    const payload = items.map((item) => ({
      description: item.description.trim(),
      amount: Number(item.amount),
      category: item.category,
      occurred_on: item.occurred_on,
    }))
    if (payload.some((item) => !item.description || !(item.amount > 0))) {
      setError('Every row needs a description and an amount above zero.')
      return
    }
    setPhase('saving')
    setError('')
    try {
      const source = inputMode === 'voice' ? 'voice' : meta?.source === 'sarvam' ? 'ai' : 'manual'
      const created = await api.createBulk(payload, source)
      const sum = created.reduce((acc, tx) => acc + tx.amount, 0)
      setSavedCount(created.length)
      setSavedTotal(sum)
      setPhase('saved')
      push(`Saved ${created.length} ${created.length === 1 ? 'expense' : 'expenses'} · ${formatINR(sum)}`, {
        actionLabel: 'Undo',
        duration: 9000,
        onAction: async () => {
          try {
            await Promise.all(created.map((tx) => api.deleteTransaction(tx.id)))
            push('Undone — those expenses were removed.')
          } catch (err) {
            push(err.message, { error: true })
          }
        },
      })
    } catch (err) {
      setError(err.message)
      setPhase('confirm')
    }
  }

  // ------------------------------------------------------------------ voice

  const startRecording = async () => {
    setError('')
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('Voice recording is not supported in this browser. Type your expense instead.')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      recorder.stream = stream
      chunksRef.current = []
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data)
      }
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop())
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        if (!blob.size) {
          setError('The recording was empty. Try again.')
          return
        }
        setTranscribing(true)
        try {
          const res = await api.transcribe(blob, 'recording.webm')
          setText(res.transcript)
          setTranscribing(false)
          runParse(res.transcript, 'auto', 'voice')
        } catch (err) {
          setTranscribing(false)
          setError(err.message)
        }
      }
      recorder.start()
      recorderRef.current = recorder
      setRecording(true)
    } catch (err) {
      setError(
        err?.name === 'NotAllowedError'
          ? 'Microphone permission was blocked. Allow it in the browser and try again.'
          : `Could not start recording: ${err.message}`,
      )
    }
  }

  const stopRecording = () => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop()
    setRecording(false)
  }

  // ----------------------------------------------------------------- manual

  const saveManual = async () => {
    const amount = Number(manual.amount)
    if (!manual.description.trim() || !(amount > 0)) {
      setError('Add a description and an amount above zero.')
      return
    }
    setError('')
    setManualBusy(true)
    try {
      const created = await api.createTransaction({
        description: manual.description.trim(),
        amount,
        category: manual.category,
        occurred_on: manual.occurred_on,
      })
      push(`Saved ${created.description} · ${formatINR(created.amount)}`, {
        actionLabel: 'Undo',
        onAction: async () => {
          try {
            await api.deleteTransaction(created.id)
            push('Undone — the expense was removed.')
          } catch (err) {
            push(err.message, { error: true })
          }
        },
      })
      setManual(emptyManual())
      setManualOpen(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setManualBusy(false)
    }
  }

  // ----------------------------------------------------------------- render

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Talk-to-track</p>
          <h1>Add an expense</h1>
          <p className="sub">
            Type or say it the way you would tell a friend. Nothing is saved until you confirm.
          </p>
        </div>
      </header>

      {error && (
        <div className="banner banner-error" role="alert" style={{ marginBottom: 16 }}>
          <AlertCircle size={17} />
          <div>
            {error}
            {parseFailed && (
              <div style={{ marginTop: 8 }}>
                <button
                  type="button"
                  className="btn btn-soft btn-sm"
                  onClick={() => runParse(text, 'local', inputMode)}
                >
                  Try the offline parser instead
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {phase === 'saved' ? (
        <section className="card">
          <div className="empty">
            <span
              className="empty-icon"
              style={{ color: '#1c7a63', background: 'var(--mint-soft)' }}
            >
              <Check size={28} />
            </span>
            <h3>
              Saved {savedCount} {savedCount === 1 ? 'expense' : 'expenses'} · {formatINR(savedTotal)}
            </h3>
            <p>
              They are in your records and the dashboard already includes them. Use Undo in the
              toast if you need to take it back.
            </p>
            <div className="empty-actions">
              <button type="button" className="btn btn-primary" onClick={reset}>
                <Plus size={16} /> Add another
              </button>
              <Link to="/transactions" className="btn btn-soft">
                View records
              </Link>
              <Link to="/insights" className="btn btn-ghost">
                See Money Mirror
              </Link>
            </div>
          </div>
        </section>
      ) : (
        <>
          <section className="card composer">
            <div className="composer-top">
              <span className="spark">
                <Sparkles size={18} />
              </span>
              <div>
                <h2>What did you spend on?</h2>
                <p>Several expenses in one sentence are fine.</p>
              </div>
            </div>

            <label className="label" htmlFor="expense-text" style={{ display: 'block', marginBottom: 6 }}>
              Your expenses
            </label>
            <textarea
              id="expense-text"
              className="textarea"
              placeholder="Tell me what you spent today..."
              value={text}
              onChange={(event) => setText(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) runParse(text)
              }}
              disabled={phase === 'parsing' || phase === 'saving'}
            />

            <div className="composer-actions">
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => runParse(text)}
                disabled={phase === 'parsing' || !text.trim()}
              >
                {phase === 'parsing' ? (
                  <Loader2 size={16} className="spin" />
                ) : (
                  <Send size={16} />
                )}
                {phase === 'parsing' ? 'Reading…' : 'Send'}
              </button>

              {recording ? (
                <button type="button" className="btn btn-danger" onClick={stopRecording}>
                  <Square size={14} /> Stop recording
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-soft"
                  onClick={startRecording}
                  disabled={transcribing || phase === 'parsing'}
                >
                  {transcribing ? <Loader2 size={16} className="spin" /> : <Mic size={16} />}
                  {transcribing ? 'Transcribing…' : 'Record voice'}
                </button>
              )}

              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => setManualOpen((value) => !value)}
              >
                {manualOpen ? <X size={16} /> : <Plus size={16} />}
                {manualOpen ? 'Close manual entry' : 'Add manually'}
              </button>
            </div>

            {recording && (
              <p className="recording" style={{ marginTop: 12 }}>
                <i /> Recording… say your expenses, then tap stop.
              </p>
            )}

            <div className="chips" style={{ marginTop: 16 }}>
              {EXAMPLES.map((example) => (
                <button
                  key={example}
                  type="button"
                  className="chip"
                  onClick={() => setText(example)}
                >
                  {example}
                </button>
              ))}
            </div>
          </section>

          {manualOpen && (
            <section className="card" style={{ marginTop: 20 }}>
              <div className="card-head">
                <div>
                  <div className="card-title">Add manually</div>
                  <div className="card-sub">A plain form, no AI involved.</div>
                </div>
              </div>
              <div className="confirm-item" style={{ borderBottom: 'none', paddingTop: 0 }}>
                <div className="field">
                  <label className="label" htmlFor="manual-desc">
                    What
                  </label>
                  <input
                    id="manual-desc"
                    className="input"
                    placeholder="e.g. Lunch in canteen"
                    value={manual.description}
                    onChange={(event) =>
                      setManual({ ...manual, description: event.target.value })
                    }
                  />
                </div>
                <div className="field">
                  <label className="label" htmlFor="manual-amount">
                    Amount (₹)
                  </label>
                  <input
                    id="manual-amount"
                    className="input input-amount"
                    type="number"
                    inputMode="decimal"
                    min="0"
                    step="0.01"
                    placeholder="0"
                    value={manual.amount}
                    onChange={(event) => setManual({ ...manual, amount: event.target.value })}
                  />
                </div>
                <div className="field">
                  <label className="label" htmlFor="manual-category">
                    Category
                  </label>
                  <select
                    id="manual-category"
                    className="select"
                    value={manual.category}
                    onChange={(event) => setManual({ ...manual, category: event.target.value })}
                  >
                    {categories.map((name) => (
                      <option key={name} value={name}>
                        {name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label className="label" htmlFor="manual-date">
                    Date
                  </label>
                  <input
                    id="manual-date"
                    className="input"
                    type="date"
                    max={todayISO()}
                    value={manual.occurred_on}
                    onChange={(event) =>
                      setManual({ ...manual, occurred_on: event.target.value })
                    }
                  />
                </div>
                <span />
              </div>
              <div className="confirm-foot">
                <span className="confirm-total">Saves straight away</span>
                <button
                  type="button"
                  className="btn btn-lav"
                  onClick={saveManual}
                  disabled={manualBusy}
                >
                  <Check size={16} /> {manualBusy ? 'Saving…' : 'Save expense'}
                </button>
              </div>
            </section>
          )}

          {phase === 'confirm' && (
            <section className="card" style={{ marginTop: 20 }}>
              <div className="card-head">
                <div>
                  <div className="card-title">Check before saving</div>
                  <div className="card-sub">
                    {meta?.source === 'sarvam'
                      ? `Parsed by Sarvam (${meta.model})`
                      : 'Parsed by the built-in offline parser'}{' '}
                    · edit anything that looks off
                  </div>
                </div>
                <span className="badge badge-lav">
                  {items.length} {items.length === 1 ? 'expense' : 'expenses'}
                </span>
              </div>

              {meta?.notice && (
                <div className="banner banner-info" style={{ marginBottom: 12 }}>
                  <Info size={16} />
                  <div>{meta.notice}</div>
                </div>
              )}

              {unclear.length > 0 && (
                <div className="banner banner-warn" style={{ marginBottom: 12 }}>
                  <AlertTriangle size={16} />
                  <div>
                    <strong>I need a little more detail:</strong>
                    {unclear.map((entry, index) => (
                      <div key={index}>
                        “{entry.text}” — {entry.reason}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {items.length === 0 ? (
                <p className="card-sub">
                  Nothing to save yet. Add the missing detail above and send it again.
                </p>
              ) : (
                <>
                  {items.map((item) => (
                    <div className="confirm-item" key={item.key}>
                      <div className="field">
                        <label className="label" htmlFor={`desc-${item.key}`}>
                          What
                        </label>
                        <input
                          id={`desc-${item.key}`}
                          className="input"
                          value={item.description}
                          onChange={(event) =>
                            updateItem(item.key, 'description', event.target.value)
                          }
                        />
                      </div>
                      <div className="field">
                        <label className="label" htmlFor={`amount-${item.key}`}>
                          Amount (₹)
                        </label>
                        <input
                          id={`amount-${item.key}`}
                          className="input input-amount"
                          type="number"
                          inputMode="decimal"
                          min="0"
                          step="0.01"
                          value={item.amount}
                          onChange={(event) => updateItem(item.key, 'amount', event.target.value)}
                        />
                      </div>
                      <div className="field">
                        <label className="label" htmlFor={`cat-${item.key}`}>
                          Category
                        </label>
                        <select
                          id={`cat-${item.key}`}
                          className="select"
                          value={item.category}
                          onChange={(event) =>
                            updateItem(item.key, 'category', event.target.value)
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
                        <label className="label" htmlFor={`date-${item.key}`}>
                          Date
                        </label>
                        <input
                          id={`date-${item.key}`}
                          className="input"
                          type="date"
                          max={todayISO()}
                          value={item.occurred_on}
                          onChange={(event) =>
                            updateItem(item.key, 'occurred_on', event.target.value)
                          }
                        />
                      </div>
                      <button
                        type="button"
                        className="btn-icon danger"
                        onClick={() => removeItem(item.key)}
                        aria-label={`Remove ${item.description || 'item'}`}
                      >
                        <Trash2 size={17} />
                      </button>
                    </div>
                  ))}

                  <div className="confirm-foot">
                    <div className="confirm-total">
                      Total to save
                      <strong className="num">{formatINR(total)}</strong>
                    </div>
                    <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                      <button type="button" className="btn btn-ghost" onClick={reset}>
                        Cancel
                      </button>
                      <button
                        type="button"
                        className="btn btn-lav"
                        onClick={saveItems}
                        disabled={phase === 'saving' || items.length === 0}
                      >
                        {phase === 'saving' ? (
                          <Loader2 size={16} className="spin" />
                        ) : (
                          <Check size={16} />
                        )}
                        {phase === 'saving' ? 'Saving…' : `Confirm & save ${items.length}`}
                      </button>
                    </div>
                  </div>
                </>
              )}
            </section>
          )}
        </>
      )}
    </div>
  )
}
