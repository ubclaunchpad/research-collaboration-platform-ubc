import { searchMatches } from '../api'
import { useLoad } from '../useLoad'
import { ErrorBox, Loading } from './states'

export function Results() {
  const { data, error, loading, retry } = useLoad(searchMatches, [])
  if (loading) return <Loading what="your matches" />
  if (error) {
    const noProfile = error.includes('profile')
    return noProfile ? (
      <div className="card">
        <p>{error}</p>
        <a className="button" href="#/profile">
          Edit profile
        </a>
      </div>
    ) : (
      <ErrorBox message={error} retry={retry} />
    )
  }
  if (!data || data.length === 0)
    return (
      <div className="card">
        <h2>No matches yet</h2>
        <p className="muted">
          No professors match your current interests. Try broader interests or add a few more.
        </p>
        <a className="button" href="#/profile">
          Edit profile
        </a>
      </div>
    )

  return (
    <section>
      <h1>Your matches</h1>
      <p className="muted">
        {data.length} professors, ranked by research fit. A match doesn't mean they have an
        opening.
      </p>
      <ol className="matches">
        {data.map((m, i) => (
          <li key={m.researcher_id} className="card">
            <div className="row">
              <h2>
                <a href={`#/prof/${m.researcher_id}`}>{m.full_name}</a>
              </h2>
              <span className="muted">Rank {i + 1}</span>
            </div>
            <p className="muted">
              {[m.title, m.department].filter(Boolean).join(' · ')}
              {m.labs?.length ? ` · ${m.labs.join(', ')}` : ''}
            </p>
            <p>
              <strong>Why this matched:</strong> {m.why}
            </p>
            {m.topics.length > 0 && (
              <ul className="tags">
                {m.topics.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
    </section>
  )
}
