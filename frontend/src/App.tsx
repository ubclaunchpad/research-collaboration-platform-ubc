import { useEffect, useState } from 'react'
import { USE_FAKE_API } from './api'
import brandMark from './assets/brand-mark.svg'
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

  const page = hash.split('/')[1] || 'profile'
  const navLink = (href: string, label: string, active: boolean) => (
    <a className="navlink" href={href} aria-current={active ? 'page' : undefined}>
      {label}
    </a>
  )

  return (
    <>
      <header className="topnav">
        <a className="brand" href={email ? '#/results' : '#'}>
          <img src={brandMark} alt="" width={26} height={26} />
          Lab Matching
        </a>
        {email && (
          <nav className="navlinks" aria-label="Main">
            {navLink('#/results', 'Search', page !== 'profile')}
            {navLink('#/profile', 'Your profile', page === 'profile')}
          </nav>
        )}
        <div className="spacer" />
        {email && (
          <div className="account">
            <span>{email}</span>
            <span className="avatar" aria-hidden="true">
              {email.slice(0, 2)}
            </span>
            <button
              className="btn ghost"
              onClick={() => void signOut().then(() => setEmail(null))}
            >
              Sign out
            </button>
          </div>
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
      <footer className="footer">
        <span>Lab Matching · LaunchPad</span>
      </footer>
    </>
  )
}

export default App
