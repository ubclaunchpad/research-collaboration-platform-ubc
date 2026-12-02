import { getResearcher } from '../api'
import { useLoad } from '../useLoad'
import { ErrorBox, Loading } from './states'

export function Prof({ id }: { id: string }) {
  const { data: p, error, loading, retry } = useLoad(() => getResearcher(id), [id])
  if (loading) return <Loading what="professor" />
  if (error || !p) return <ErrorBox message={error} retry={retry} />

  return (
    <section>
      <a href="#/results">← Back to matches</a>
      <h1>{p.full_name}</h1>
      <p className="muted">{[p.title, p.department, ...p.labs].filter(Boolean).join(' · ')}</p>

      <div className="two-col">
        <div>
          <div className="card">
            <h2>Research topics</h2>
            {p.topics.length ? (
              <ul className="tags">
                {p.topics.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
            ) : (
              <p className="muted">No topics yet.</p>
            )}
          </div>
          <div className="card">
            <h2>Papers</h2>
            {p.recent_papers.length ? (
              <ul className="papers">
                {p.recent_papers.map((paper) => (
                  <li key={paper.title}>
                    {paper.doi ? (
                      <a href={paper.doi} target="_blank" rel="noreferrer">
                        {paper.title}
                      </a>
                    ) : (
                      paper.title
                    )}{' '}
                    <span className="muted">({paper.year ?? 'n.d.'})</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted">No papers found.</p>
            )}
          </div>
        </div>
        <aside className="card">
          <h2>Interested in this research?</h2>
          <p className="muted">
            Get a short draft you can edit. Nothing is sent until you send it yourself.
          </p>
          <a className="button" href={`#/draft/${p.researcher_id}`}>
            Draft email
          </a>
          <h3>Learn more</h3>
          <ul className="links">
            {p.profile_url && (
              <li>
                <a href={p.profile_url} target="_blank" rel="noreferrer">
                  UBC profile page
                </a>
              </li>
            )}
            {p.personal_page && (
              <li>
                <a href={p.personal_page} target="_blank" rel="noreferrer">
                  Personal website
                </a>
              </li>
            )}
          </ul>
          <p className="muted small">Recruiting status not confirmed.</p>
        </aside>
      </div>
    </section>
  )
}
