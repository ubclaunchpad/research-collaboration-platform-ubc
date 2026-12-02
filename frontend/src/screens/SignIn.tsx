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
      <div>
        <h1>Your next research opportunity starts here.</h1>
        <p className="muted">
          Find UBC professors whose research matches your interests, then reach out with a draft
          you can edit and send yourself.
        </p>
      </div>
      <div className="card">
        {sentTo ? (
          <>
            <h2>Check your UBC email</h2>
            <p>
              We sent a sign-in link to <strong>{sentTo}</strong>. Open it to continue.
            </p>
            <button className="secondary" onClick={() => setSentTo(null)}>
              Use a different email
            </button>
          </>
        ) : (
          <form onSubmit={submit}>
            <h2>Sign in</h2>
            <label>
              UBC email
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@student.ubc.ca"
                aria-invalid={!!error}
                disabled={sending}
                required
              />
            </label>
            {error && <p className="error">{error}</p>}
            <button disabled={sending}>{sending ? 'Sending link…' : 'Continue'}</button>
          </form>
        )}
      </div>
    </div>
  )
}
