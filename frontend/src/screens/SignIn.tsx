import { useState, type FormEvent } from 'react'
import { isUbcEmail, sendSignInLink } from '../auth'

export function SignIn({ onSignedIn }: { onSignedIn: () => void }) {
  const [email, setEmail] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  const [sentTo, setSentTo] = useState<string | null>(null)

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
          <>
            <h2 className="heading">Check your UBC email</h2>
            <p>
              We sent a sign-in link to <strong>{sentTo}</strong>. Open it to continue.
            </p>
            <button className="btn secondary" onClick={() => setSentTo(null)}>
              Use a different email
            </button>
          </>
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
            {error && (
              <p className="error" id="signin-error" role="alert">
                {error}
              </p>
            )}
            <button className="btn block" disabled={sending}>
              {sending ? 'Sending link…' : 'Continue'}
            </button>
            <p className="small secondary-text">
              UBC email addresses only. We email you a secure sign-in link.
            </p>
          </form>
        )}
      </div>
    </div>
  )
}
