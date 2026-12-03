import { useState, type FormEvent, type KeyboardEvent } from 'react'
import { getProfile, saveProfile, type LookingFor, type Profile as P } from '../api'
import searchIcon from '../assets/search.svg'
import { useLoad } from '../useLoad'
import { ErrorBox, Loading } from './states'

const OPTIONS: [LookingFor, string, string][] = [
  ['URA', 'URA', 'Undergraduate research award'],
  ['RA', 'RA', 'Research assistant'],
  ['directed_studies', 'Directed studies', 'For-credit research course'],
]

const toList = (s: string) => s.split(',').map((x) => x.trim()).filter(Boolean)
const addTo = (list: string[], text: string) => [
  ...list,
  ...toList(text).filter((t) => !list.some((x) => x.toLowerCase() === t.toLowerCase())),
]

export function Profile({ onSaved }: { onSaved: () => void }) {
  const { data, error, loading, retry } = useLoad(getProfile, [])
  if (loading) return <Loading what="your profile" />
  if (error || !data) return <ErrorBox message={error} retry={retry} />
  return <ProfileForm initial={data} onSaved={onSaved} />
}

// Search-bar style field: type a topic, press Enter or comma to add it as a chip.
function TagInput(props: {
  label: string
  placeholder: string
  empty: string
  tags: string[]
  pending: string
  onTags: (tags: string[]) => void
  onPending: (text: string) => void
  disabled: boolean
}) {
  const { label, placeholder, empty, tags, pending, onTags, onPending, disabled } = props
  const commit = () => {
    onTags(addTo(tags, pending))
    onPending('')
  }
  function onKey(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault()
      commit()
    } else if (e.key === 'Backspace' && !pending && tags.length) {
      onTags(tags.slice(0, -1))
    }
  }
  return (
    <div className="stack" style={{ gap: 10 }}>
      <label className="field">
        <span>{label}</span>
        <div className="searchbar">
          <img src={searchIcon} alt="" width={18} height={18} />
          <input
            value={pending}
            onChange={(e) => onPending(e.target.value)}
            onKeyDown={onKey}
            onBlur={commit}
            placeholder={placeholder}
            disabled={disabled}
          />
        </div>
      </label>
      {tags.length ? (
        <ul className="chips" aria-label={`Chosen ${label.replace(' *', '').toLowerCase()}`}>
          {tags.map((t) => (
            <li key={t} className="chip">
              {t}
              <button
                type="button"
                className="remove"
                aria-label={`Remove ${t}`}
                onClick={() => onTags(tags.filter((x) => x !== t))}
                disabled={disabled}
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="small secondary-text">{empty}</p>
      )}
    </div>
  )
}

function ProfileForm({ initial, onSaved }: { initial: P; onSaved: () => void }) {
  const [name, setName] = useState(initial.full_name ?? '')
  const [year, setYear] = useState(initial.year ? String(initial.year) : '')
  const [interests, setInterests] = useState(initial.interests)
  const [interestText, setInterestText] = useState('')
  const [skills, setSkills] = useState(initial.skills)
  const [skillText, setSkillText] = useState('')
  const [lookingFor, setLookingFor] = useState<LookingFor[]>(initial.looking_for)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const hasProfile = initial.interests.length > 0

  const toggle = (v: LookingFor) =>
    setLookingFor((cur) => (cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v]))

  async function submit(e: FormEvent) {
    e.preventDefault()
    const allInterests = addTo(interests, interestText)
    if (allInterests.length === 0) return setError('Add at least one research interest.')
    if (!year) return setError('Choose your year of study.')
    if (lookingFor.length === 0) return setError('Choose URA, RA or directed studies.')
    setError(null)
    setSaving(true)
    try {
      await saveProfile({
        full_name: name.trim() || null,
        program: initial.program, // not on the design's form, kept as saved
        year: Number(year),
        interests: allInterests,
        skills: addTo(skills, skillText),
        looking_for: lookingFor,
      })
      onSaved()
    } catch (err) {
      setError((err as Error).message)
      setSaving(false)
    }
  }

  const steps: [string, string, 'done' | 'current' | 'next'][] = [
    ['Verify UBC email', 'Complete', 'done'],
    ['Build your profile', hasProfile ? 'Complete' : 'In progress', hasProfile ? 'done' : 'current'],
    ['Explore labs', hasProfile ? 'Ready' : 'Up next', hasProfile ? 'current' : 'next'],
  ]

  return (
    <section className="stack" style={{ gap: 28 }}>
      <div className="stack" style={{ gap: 8 }}>
        <h1 className="page-title">Profile Setup</h1>
        <p className="small secondary-text">
          Tell us what you're curious about. We'll use your profile to help you discover relevant
          labs.
        </p>
      </div>
      <div className="with-rail rail-left">
        <aside className="card">
          <h2 className="card-title">Your next steps</h2>
          <ol className="steps rail">
            {steps.map(([title, status, state], i) => (
              <li key={title}>
                <span className={`marker ${state === 'next' ? 'done' : state}`}>
                  {state === 'done' ? '✓' : i + 1}
                </span>
                <span>
                  <span className="label" style={{ display: 'block' }}>
                    {title}
                  </span>
                  <span className="secondary-text">{status}</span>
                </span>
              </li>
            ))}
          </ol>
        </aside>
        <form className="card" onSubmit={submit} noValidate>
          <div className="row between">
            <h2 className="card-title">Your research profile</h2>
            <span className="small secondary-text">* Required</span>
          </div>
          <div className="with-rail" style={{ gridTemplateColumns: 'repeat(2, minmax(0, 1fr))' }}>
            <label className="field">
              <span>Full name *</span>
              <input
                className="input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Jordan Lee"
                required
                disabled={saving}
              />
            </label>
            <label className="field">
              <span>Year of study *</span>
              <select
                className="input"
                value={year}
                onChange={(e) => setYear(e.target.value)}
                disabled={saving}
              >
                <option value="">Select your year</option>
                {[1, 2, 3, 4, 5].map((y) => (
                  <option key={y} value={y}>
                    Year {y}
                  </option>
                ))}
              </select>
            </label>
            <TagInput
              label="Research interests *"
              placeholder="Add research interests"
              empty="No interests selected yet."
              tags={interests}
              pending={interestText}
              onTags={setInterests}
              onPending={setInterestText}
              disabled={saving}
            />
            <TagInput
              label="Skills"
              placeholder="Add skills"
              empty="No skills added yet."
              tags={skills}
              pending={skillText}
              onTags={setSkills}
              onPending={setSkillText}
              disabled={saving}
            />
          </div>
          <fieldset className="stack tight" style={{ border: 0, padding: 0, margin: 0 }}>
            <legend className="label" style={{ padding: 0, marginBottom: 12 }}>
              What are you looking for? *
            </legend>
            <p className="small secondary-text">Select all that apply.</p>
            <div className="chips">
              {OPTIONS.map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  className="chip"
                  aria-pressed={lookingFor.includes(value)}
                  onClick={() => toggle(value)}
                  disabled={saving}
                >
                  {lookingFor.includes(value) && <span aria-hidden="true">✓</span>}
                  {label}
                </button>
              ))}
            </div>
            <div className="row small" style={{ gap: 20, alignItems: 'flex-start' }}>
              {OPTIONS.map(([value, label, hint]) => (
                <div key={value} style={{ flex: 1, minWidth: 140 }}>
                  <div className="label">{label}</div>
                  <div className="secondary-text">{hint}</div>
                </div>
              ))}
            </div>
          </fieldset>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <div className="row between" style={{ padding: '10px 0' }}>
            {hasProfile ? (
              <a className="btn secondary" href="#/results">
                Back
              </a>
            ) : (
              <span />
            )}
            <button className="btn" disabled={saving}>
              {saving ? 'Saving…' : 'Save & continue'}
            </button>
          </div>
        </form>
      </div>
    </section>
  )
}
