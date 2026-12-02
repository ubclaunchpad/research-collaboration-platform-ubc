import { useState, type FormEvent } from 'react'
import { getProfile, saveProfile, type LookingFor, type Profile as P } from '../api'
import { useLoad } from '../useLoad'
import { ErrorBox, Loading } from './states'

const OPTIONS: [LookingFor, string, string][] = [
  ['URA', 'URA', 'Undergraduate research award'],
  ['RA', 'RA', 'Research assistant'],
  ['directed_studies', 'Directed studies', 'For-credit research course'],
]

const toList = (s: string) => s.split(',').map((x) => x.trim()).filter(Boolean)

export function Profile({ onSaved }: { onSaved: () => void }) {
  const { data, error, loading, retry } = useLoad(getProfile, [])
  if (loading) return <Loading what="your profile" />
  if (error || !data) return <ErrorBox message={error} retry={retry} />
  return <ProfileForm initial={data} onSaved={onSaved} />
}

function ProfileForm({ initial, onSaved }: { initial: P; onSaved: () => void }) {
  const [name, setName] = useState(initial.full_name ?? '')
  const [program, setProgram] = useState(initial.program ?? '')
  const [year, setYear] = useState(initial.year ? String(initial.year) : '')
  const [interests, setInterests] = useState(initial.interests.join(', '))
  const [skills, setSkills] = useState(initial.skills.join(', '))
  const [lookingFor, setLookingFor] = useState<LookingFor[]>(initial.looking_for)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const toggle = (v: LookingFor) =>
    setLookingFor((cur) => (cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v]))

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (toList(interests).length === 0) return setError('Add at least one research interest.')
    if (!year) return setError('Choose your year of study.')
    if (lookingFor.length === 0) return setError('Choose URA, RA or directed studies.')
    setError(null)
    setSaving(true)
    try {
      await saveProfile({
        full_name: name.trim() || null,
        program: program.trim() || null,
        year: Number(year),
        interests: toList(interests),
        skills: toList(skills),
        looking_for: lookingFor,
      })
      onSaved()
    } catch (err) {
      setError((err as Error).message)
      setSaving(false)
    }
  }

  return (
    <form className="card form" onSubmit={submit}>
      <h1>Your research profile</h1>
      <p className="muted">We use your profile to find professors whose research fits you.</p>
      <div className="grid">
        <label>
          Full name *
          <input value={name} onChange={(e) => setName(e.target.value)} required disabled={saving} />
        </label>
        <label>
          Year of study *
          <select value={year} onChange={(e) => setYear(e.target.value)} disabled={saving}>
            <option value="">Select your year</option>
            {[1, 2, 3, 4, 5].map((y) => (
              <option key={y} value={y}>
                Year {y}
              </option>
            ))}
          </select>
        </label>
        <label>
          Program
          <input
            value={program}
            onChange={(e) => setProgram(e.target.value)}
            placeholder="e.g. Computer Science"
            disabled={saving}
          />
        </label>
      </div>
      <label>
        Research interests * <span className="muted">(separate with commas)</span>
        <input
          value={interests}
          onChange={(e) => setInterests(e.target.value)}
          placeholder="e.g. human-computer interaction, accessibility"
          disabled={saving}
        />
      </label>
      <label>
        Skills <span className="muted">(separate with commas)</span>
        <input
          value={skills}
          onChange={(e) => setSkills(e.target.value)}
          placeholder="e.g. Python, user research"
          disabled={saving}
        />
      </label>
      <fieldset disabled={saving}>
        <legend>What are you looking for? *</legend>
        {OPTIONS.map(([value, label, hint]) => (
          <label key={value} className="check">
            <input
              type="checkbox"
              checked={lookingFor.includes(value)}
              onChange={() => toggle(value)}
            />
            {label} <span className="muted">· {hint}</span>
          </label>
        ))}
      </fieldset>
      {error && <p className="error">{error}</p>}
      <button disabled={saving}>{saving ? 'Saving…' : 'Save and find matches'}</button>
    </form>
  )
}
