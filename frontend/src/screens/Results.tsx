import { useState } from 'react'
import { getProfile, searchMatches, type Match, type Profile } from '../api'
import { useLoad } from '../useLoad'
import { ErrorBox, Loading } from './states'

const LOOKING_FOR = { URA: 'URA', RA: 'RA', directed_studies: 'directed studies' }

// Search results · Ranked (Figma, Student matches flow). The design's search
// box, filters and sort are left out: the MVP loads matches from the profile.
export function Results() {
  const { data, error, loading, retry } = useLoad(searchMatches, [])
  const profile = useLoad(getProfile, []).data

  let content
  if (loading) content = <Loading what="your matches" />
  else if (error) {
    content = error.includes('profile') ? (
      <div className="card">
        <p>{error}</p>
        <a className="btn" href="#/profile">
          Edit profile
        </a>
      </div>
    ) : (
      <ErrorBox message={error} retry={retry} />
    )
  } else if (!data || data.length === 0) {
    content = (
      <div className="card">
        <h2 className="card-title">No matches yet</h2>
        <p className="small secondary-text">
          No professors match your current interests. Try broader interests or add a few more.
        </p>
        <a className="btn secondary" href="#/profile">
          Edit profile
        </a>
      </div>
    )
  } else {
    content = (
      <>
        <div className="row between" style={{ alignItems: 'flex-end' }}>
          <p className="label">
            {data.length} {data.length === 1 ? 'professor' : 'professors'} · Sorted by research
            fit
          </p>
          {/* one order for now, kept as a control so the layout matches the design */}
          <label className="field" style={{ width: 240 }}>
            <span>Sort by</span>
            <select className="input" defaultValue="fit">
              <option value="fit">Best match</option>
            </select>
          </label>
        </div>
        <ol className="matches">
          {data.map((m, i) => (
            <MatchCard key={m.researcher_id} match={m} rank={i + 1} />
          ))}
        </ol>
      </>
    )
  }

  return (
    <div className="with-rail">
      <section className="stack">
        <div className="stack" style={{ gap: 8 }}>
          <h1 className="card-title">Find your next research connection</h1>
          <p className="small secondary-text">
            Professors whose research connects with your interests. Start with the evidence, then
            explore the lab.
          </p>
        </div>
        {content}
      </section>
      <aside className="stack" style={{ gap: 24 }}>
        {profile && <ProfileCard profile={profile} />}
        <div className="card small">
          <h2 className="label">Why this order?</h2>
          <p className="secondary-text">
            Shared research topics and related papers decide the order. Skills give context, not
            a qualification score.
          </p>
          <p className="secondary-text">
            No paid placement. No percentage scores. A research match does not confirm an opening.
          </p>
        </div>
      </aside>
    </div>
  )
}

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`

function MatchCard({ match: m, rank }: { match: Match; rank: number }) {
  const [open, setOpen] = useState(false)
  const sub = [...(m.labs ?? []).slice(0, 1), m.department].filter(Boolean).join(' · ')
  const shared = m.shared_topics ?? []
  const papers = m.related_papers ?? []
  const paperCount = m.related_paper_count ?? papers.length
  const counts = [
    shared.length > 0 && plural(shared.length, 'shared topic'),
    paperCount > 0 && plural(paperCount, 'related paper'),
  ].filter(Boolean)
  const paperLine = (p: (typeof papers)[number]) =>
    `Paper · “${p.title}”${p.year ? ` · ${p.year}` : ''}`
  return (
    <li className="card">
      <div className="result-head">
        <div className="stack xs">
          <h2 className="card-title">
            <a href={`#/prof/${m.researcher_id}`} style={{ textDecoration: 'none' }}>
              {m.full_name}
            </a>
          </h2>
          {sub && <p className="small secondary-text">{sub}</p>}
        </div>
        <div className="rank small">
          <p className="label">RANK {String(rank).padStart(2, '0')}</p>
          {counts.length > 0 ? (
            <p className="secondary-text">{counts.join(' · ')}</p>
          ) : (
            m.topics.length > 0 && (
              <p className="secondary-text">{plural(m.topics.length, 'research topic')}</p>
            )
          )}
        </div>
      </div>
      <hr className="divider" />
      <p className="label">Why this matched</p>
      <p className="small">{m.why}</p>
      {shared.length > 0 ? (
        <p className="small secondary-text">Shared topics: {shared.join(' + ')}</p>
      ) : (
        m.topics.length > 0 && (
          <p className="small secondary-text">Topics: {m.topics.slice(0, 3).join(' · ')}</p>
        )
      )}
      {papers.slice(0, open ? undefined : 1).map((p) => (
        <p key={p.title} className="small secondary-text">
          {paperLine(p)}
        </p>
      ))}
      {open && m.topics.length > 0 && (
        <p className="small secondary-text">Their research topics: {m.topics.join(' · ')}</p>
      )}
      <div className="row">
        <a className="btn secondary" href={`#/prof/${m.researcher_id}`}>
          View professor
        </a>
        <button
          type="button"
          className="btn ghost"
          aria-expanded={open}
          onClick={() => setOpen((o) => !o)}
        >
          {open ? 'Show less' : 'Why this match?'}
        </button>
      </div>
      <p className="small secondary-text">Recruiting status not confirmed</p>
    </li>
  )
}

function ProfileCard({ profile: p }: { profile: Profile }) {
  const lookingFor = p.looking_for.map((x) => LOOKING_FOR[x]).join(' or ')
  return (
    <div className="card small">
      <h2 className="label">Based on your profile</h2>
      <p>{[p.full_name, p.year && `Year ${p.year}`].filter(Boolean).join(' · ')}</p>
      {p.interests.length > 0 && (
        <div className="secondary-text">
          {p.interests.map((t) => (
            <div key={t}>{t}</div>
          ))}
        </div>
      )}
      {p.skills.length > 0 && <p className="secondary-text">{p.skills.join(' · ')}</p>}
      {lookingFor && <p className="secondary-text">Looking for {lookingFor}</p>}
      <a className="btn secondary" href="#/profile">
        Edit profile
      </a>
    </div>
  )
}
