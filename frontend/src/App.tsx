import { useEffect, useState } from 'react'
import { USE_FAKE_API } from './api'
import { getEmail, onSignInChange, signOut } from './auth'
import { Draft } from './screens/Draft'
import { Prof } from './screens/Prof'
import { Profile } from './screens/Profile'
import { Results } from './screens/Results'
import { SignIn } from './screens/SignIn'
import { Loading } from './screens/states'

// Hash routes (#/profile, #/results, #/prof/4, #/draft/4) so the back button
// works without a router library.
function useHash() {
  const [hash, setHash] = useState(window.location.hash)
  useEffect(() => {
    const onChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return hash
}

const go = (route: string) => {
  window.location.hash = route
}

function Page({ hash }: { hash: string }) {
  const [, page, id] = hash.split('/')
  if (page === 'results') return <Results />
  if (page === 'prof' && id) return <Prof id={id} />
  if (page === 'draft' && id) return <Draft id={id} />
  return <Profile onSaved={() => go('#/results')} />
}

function App() {
  const hash = useHash()
  const [email, setEmail] = useState<string | null | undefined>(undefined)

  useEffect(() => {
    const refresh = () => void getEmail().then(setEmail)
    refresh()
    return onSignInChange(refresh)
  }, [])

  return (
    <>
      <header>
        <strong>Lab Matching</strong>
        {email && (
          <nav>
            <a href="#/results">Matches</a>
            <a href="#/profile">Your profile</a>
            <span className="muted">{email}</span>
            <button
              className="secondary"
              onClick={() => void signOut().then(() => setEmail(null))}
            >
              Sign out
            </button>
          </nav>
        )}
      </header>
      {USE_FAKE_API && <p className="banner">Demo mode: sample data, nothing is saved.</p>}
      <main>
        {email === undefined ? (
          <Loading what="" />
        ) : email ? (
          <Page hash={hash} />
        ) : (
          <SignIn
            onSignedIn={() => {
              void getEmail().then(setEmail)
              go('#/profile')
            }}
          />
        )}
      </main>
    </>
  )
}

export default App
