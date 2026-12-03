import { getResearcher } from '../api'
import { useLoad } from '../useLoad'
import { ErrorBox, Loading } from './states'

// Professor detail · Research and contact (Figma, Student matches flow).
// Facts only: no bio, lab description or paper abstracts from UBC pages.
export function Prof({ id }: { id: string }) {
  const { data: p, error, loading, retry } = useLoad(() => getResearcher(id), [id])
  if (loading) return <Loading what="professor" />
  if (error || !p) return <ErrorBox message={error} retry={retry} />

  const sub = [...p.labs.slice(0, 1), p.department, 'UBC Vancouver'].filter(Boolean).join(' · ')
  const doiUrl = (doi: string) => (doi.startsWith('http') ? doi : `https://doi.org/${doi}`)

  return (
    <div className="with-rail">
      <section className="stack">
        <div className="stack tight">
          <a className="btn ghost" href="#/results" style={{ marginLeft: -16 }}>
            Back to matches
          </a>
          <h1 className="card-title">{p.full_name}</h1>
          <p className="small secondary-text">{sub}</p>
          {p.title && <p className="label">{p.title}</p>}
        </div>

        <div className="card">
          <h2 className="card-title">Research topics</h2>
          {p.topics.length ? (
            <ul className="chips">
              {p.topics.map((t) => (
                <li key={t} className="chip">
                  {t}
                </li>
              ))}
            </ul>
          ) : (
            <p className="small secondary-text">No topics yet.</p>
          )}
          <p className="small secondary-text">Topics come from their publication record (OpenAlex).</p>
        </div>

        <div className="card">
          <h2 className="card-title">Recent papers</h2>
          {p.recent_papers.length ? (
            p.recent_papers.map((paper, i) => (
              <div key={paper.title} className="stack" style={{ gap: 20 }}>
                {i > 0 && <hr className="divider" />}
                <div className="paper small">
                  <p>{paper.title}</p>
                  <p className="secondary-text">{paper.year ?? 'n.d.'}</p>
                  {paper.doi && (
                    <a
                      className="btn secondary"
                      href={doiUrl(paper.doi)}
                      target="_blank"
                      rel="noreferrer"
                    >
                      View paper
                    </a>
                  )}
                </div>
              </div>
            ))
          ) : (
            <p className="small secondary-text">No papers found.</p>
          )}
        </div>

        <div className="card">
          <h2 className="card-title">About the lab</h2>
          <div className="small secondary-text">
            {p.department && <div>Department · {p.department}</div>}
            <div>Campus · UBC Vancouver</div>
            {p.labs.length > 0 && <div>Research groups · {p.labs.join(', ')}</div>}
          </div>
          {(p.profile_url || p.personal_page) && (
            <div className="row">
              {p.profile_url && (
                <a className="btn secondary" href={p.profile_url} target="_blank" rel="noreferrer">
                  UBC profile page
                </a>
              )}
              {p.personal_page && (
                <a className="btn ghost" href={p.personal_page} target="_blank" rel="noreferrer">
                  Personal website
                </a>
              )}
            </div>
          )}
          <p className="small secondary-text">
            Read the original sources to confirm research direction and current information.
          </p>
        </div>
      </section>

      <aside className="stack" style={{ gap: 24 }}>
        <div className="card">
          <h2 className="card-title">Interested in this research?</h2>
          <p className="small secondary-text">
            Start with a paper you genuinely want to discuss. Your draft can include your interests
            and relevant experience.
          </p>
          <a className="btn" href={`#/draft/${p.researcher_id}`}>
            Draft email
          </a>
          <p className="small secondary-text">
            You review and edit the draft. Nothing is sent automatically.
          </p>
          <p className="label">Recruiting status · Not confirmed</p>
        </div>
      </aside>
    </div>
  )
}
