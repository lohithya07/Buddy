import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, Eye, Mic, ShieldCheck, Sparkles, Wallet } from 'lucide-react'
import { api } from '../services/api'

const POINTS = [
  { icon: Mic, text: 'Say or type an expense the way you would tell a friend.' },
  { icon: Eye, text: 'See the small repeats you would normally miss.' },
  { icon: Sparkles, text: 'A weekly Money Mirror in plain, kind language.' },
  { icon: ShieldCheck, text: 'No bank login, no card details, ever.' },
]

export default function Welcome({ onDone }) {
  const navigate = useNavigate()
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  const start = () => {
    onDone()
    navigate('/')
  }

  const exploreDemo = async () => {
    setBusy('demo')
    setError('')
    try {
      await api.seedDemo()
      onDone()
      navigate('/')
    } catch (err) {
      if (err.status === 409) {
        // Records already exist - just go to the dashboard.
        onDone()
        navigate('/')
      } else {
        setError(err.message)
      }
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="welcome">
      <div className="welcome-glow" />
      <div className="welcome-inner">
        <div className="welcome-copy">
          <div className="brand">
            <span className="brand-mark">
              <Wallet size={21} />
            </span>
            <div>
              <div className="brand-name">Budget Buddy</div>
              <div className="brand-tag">AI-powered financial awareness</div>
            </div>
          </div>

          <h1>
            Don&rsquo;t just track money.
            <br />
            <span className="grad-text">Understand it.</span>
          </h1>

          <p className="welcome-lead">
            Budget Buddy turns your everyday expenses into plain-language insights about how you
            actually spend — backed by your own records, never made up.
          </p>

          <ul className="welcome-points">
            {POINTS.map(({ icon: Icon, text }) => (
              <li key={text}>
                <Icon size={18} />
                <span>{text}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="welcome-card">
          <h2>Welcome to Budget Buddy</h2>
          <p>Let&rsquo;s understand where your money goes.</p>

          {error && (
            <div className="banner banner-error" role="alert">
              {error}
            </div>
          )}

          <button type="button" className="btn btn-primary btn-lg" onClick={start}>
            Get started <ArrowRight size={17} />
          </button>
          <button
            type="button"
            className="btn btn-outline btn-lg"
            onClick={exploreDemo}
            disabled={busy === 'demo'}
          >
            {busy === 'demo' ? 'Loading demo…' : 'Explore demo'}
          </button>

          <p className="welcome-fine">
            The demo loads two weeks of sample expenses so you can look around. Your real records
            stay yours.
          </p>
        </div>
      </div>
    </div>
  )
}
