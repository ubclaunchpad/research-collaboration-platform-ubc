import { useEffect, useState, type FormEvent } from 'react'
import { isUbcEmail, sendSignInLink, verifyCode } from '../auth'

// Supabase sends a failed link back as #error_description=... (for example when
// a mail scanner opened the one-time link first).
function linkError(): string | null {
  const msg = new URLSearchParams(window.location.hash.slice(1)).get('error_description')
  return msg && `${msg}. Use the code from the email instead, or send a new one.`
}

export function SignIn({ onSignedIn }: { onSignedIn: () => void }) {
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(linkError)
  const [sending, setSending] = useState(false)
  const [sentTo, setSentTo] = useState<string | null>(null)

  // drop the error from the URL so a reload doesn't show it again
  useEffect(() => {
    if (window.location.hash.includes('error_description'))
      history.replaceState(null, '', window.location.pathname)
  }, [])

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!isUbcEmail(email)) {
      setError('Use your UBC email address.')
      return
    }
    setError(null)
    setSending(true)
    try {
      if (await sendSignInLink(email)) onSignedIn()
      else setSentTo(email.trim())
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setSending(false)
    }
  }

  async function submitCode(e: FormEvent) {
    e.preventDefault()
    if (!sentTo || !code.trim()) return
    setError(null)
    setSending(true)
    try {
      await verifyCode(sentTo, code)
      onSignedIn()
    } catch (err) {
      setError((err as Error).message)
      setSending(false)
    }
  }

  const errorBox = error && (
    <p className="error" id="signin-error" role="alert">
      {error}
    </p>
  )

  return (
    <div className="signin">
      <div className="stack" style={{ gap: 28 }}>
        <h1 className="display">Your next research opportunity starts here.</h1>
        <p className="secondary-text" style={{ lineHeight: '24px' }}>
          Find UBC professors whose research matches your interests, then reach out with a draft
          you can edit and send yourself.
        </p>
        <ol className="steps">
          {['Sign in with your UBC email', 'Build your research profile', 'Find your next lab'].map(
            (step, i) => (
              <li key={step}>
                <span className="marker">{i + 1}</span>
                <span className="secondary-text">{step}</span>
              </li>
            ),
          )}
        </ol>
      </div>
      <div className="card" style={{ alignSelf: 'start' }}>
        {sentTo ? (
          <form className="stack" onSubmit={submitCode} noValidate>
            <h2 className="heading">Check your UBC email</h2>
            <p>
              We sent a sign-in link and code to <strong>{sentTo}</strong>. Open the link, or enter
              the code here.
            </p>
            <label className="field">
              <span>Sign-in code</span>
              <input
                className="input"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                inputMode="numeric"
                autoComplete="one-time-code"
                placeholder="123456"
                aria-invalid={!!error}
                aria-describedby={error ? 'signin-error' : undefined}
                disabled={sending}
              />
            </label>
            {errorBox}
            <button className="btn block" disabled={sending || !code.trim()}>
              {sending ? 'Checking…' : 'Sign in'}
            </button>
            <button
              type="button"
              className="btn ghost"
              onClick={() => {
                setSentTo(null)
                setCode('')
                setError(null)
              }}
            >
              Use a different email
            </button>
          </form>
        ) : (
          <form className="stack" onSubmit={submit} noValidate>
            <h2 style={{ fontSize: 28, lineHeight: 'normal' }}>Sign in to Lab Matching</h2>
            <label className="field">
              <span>UBC email</span>
              <input
                className="input"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="your_cwl@student.ubc.ca"
                aria-invalid={!!error}
                aria-describedby={error ? 'signin-error' : undefined}
                disabled={sending}
                required
              />
            </label>
            {errorBox}
            <button className="btn block" disabled={sending}>
              {sending ? 'Sending…' : 'Continue'}
            </button>
            <p className="small secondary-text">
              UBC email addresses only. We email you a secure sign-in link and code.
            </p>
          </form>
        )}
      </div>
    </div>
  )
}
