import { useState } from 'react'
import { createDraft, getResearcher, type Draft as D, type Researcher } from '../api'
import { mailtoLink, outlookLink } from '../draftLinks'
import { useLoad } from '../useLoad'
import { ErrorBox } from './states'

// A · Draft review (Figma, RES-67 Outreach flow). We never send: the student
// opens the draft in their own email, or copies it.
export function Draft({ id }: { id: string }) {
  const { data, error, loading, retry } = useLoad(() => createDraft(id), [id])
  const prof = useLoad(() => getResearcher(id), [id]).data
  if (loading)
    return (
      <p className="small secondary-text" role="status">
        Writing a draft from your profile and their papers…
      </p>
    )
  if (error || !data) return <ErrorBox message={error} retry={retry} />
  return (
    <DraftEditor
      key={data.subject + data.body}
      initial={data}
      id={id}
      prof={prof}
      onRegenerate={retry}
    />
  )
}

const initials = (name: string) =>
  name
    .split(/\s+/)
    .filter((w) => !/^(dr|prof)\.?$/i.test(w))
    .map((w) => w[0])
    .slice(0, 2)
    .join('')

function DraftEditor(props: {
  initial: D
  id: string
  prof: Researcher | null
  onRegenerate: () => void
}) {
  const { initial, id, prof, onRegenerate } = props
  const [subject, setSubject] = useState(initial.subject)
  const [body, setBody] = useState(initial.body)
  const [copied, setCopied] = useState(false)
  const draft = { to: initial.to, subject, body }
  const name = prof?.full_name ?? 'the professor'
  const edited = subject !== initial.subject || body !== initial.body
  const words = body.trim() ? body.trim().split(/\s+/).length : 0

  async function copy() {
    await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`)
    setCopied(true)
  }

  return (
    <section className="stack" style={{ gap: 24 }}>
      <a className="small secondary-text" href={`#/prof/${id}`} style={{ textDecoration: 'none' }}>
        ← {[prof?.full_name, prof?.labs[0]].filter(Boolean).join(' · ') || 'Back to professor'}
      </a>
      <div className="row">
        <h1 className="heading">Email draft to {name}</h1>
        <span className="status-tag">Draft</span>
      </div>
      <div className="notice" role="note">
        <span className="label" aria-hidden="true" style={{ fontSize: 15, lineHeight: '22px' }}>
          ⓘ
        </span>
        <div>
          <p className="label" style={{ fontSize: 15, lineHeight: '22px' }}>
            You send this email yourself, from your own account.
          </p>
          <p className="small">
            We never send emails for you. Each button below opens a new message in your own email,
            ready for you to check and press send.
          </p>
        </div>
      </div>

      <div className="with-rail" style={{ gridTemplateColumns: '340px minmax(0, 1fr)' }}>
        <aside className="card compact">
          <div className="row" style={{ flexWrap: 'nowrap' }}>
            <span className="avatar lg" aria-hidden="true">
              {prof ? initials(prof.full_name) : ''}
            </span>
            <div>
              <p className="title">{name}</p>
              <p className="small secondary-text">
                {[prof?.department, prof?.labs[0]].filter(Boolean).join(' · ')}
              </p>
            </div>
          </div>
          {prof && prof.topics.length > 0 && (
            <>
              <p className="label secondary-text">Research topics</p>
              <ul className="chips" style={{ gap: 6 }}>
                {prof.topics.slice(0, 5).map((t) => (
                  <li key={t} className="tag">
                    {t}
                  </li>
                ))}
              </ul>
            </>
          )}
          {initial.to && (
            <div>
              <p className="label secondary-text">Email</p>
              <p>{initial.to}</p>
            </div>
          )}
          <a className="btn ghost" href={`#/prof/${id}`}>
            View profile
          </a>
        </aside>

        <div className="card compact">
          <div className="row between" style={{ flexWrap: 'nowrap' }}>
            <div>
              <h2 className="title">Your draft</h2>
              <p className="small secondary-text">
                AI-drafted from your profile and {name}'s papers. Edit anything.
              </p>
            </div>
            <button className="btn secondary" type="button" onClick={onRegenerate}>
              ↻ Regenerate
            </button>
          </div>
          <div className="row" style={{ flexWrap: 'nowrap' }}>
            <span className="label secondary-text">To</span>
            <span>
              {initial.to ? `${name} <${initial.to}>` : 'No email on file. Copy the draft instead.'}
            </span>
          </div>
          <label className="field">
            <span>Subject</span>
            <input className="input" value={subject} onChange={(e) => setSubject(e.target.value)} />
          </label>
          <label className="field">
            <span>Message</span>
            <textarea className="input" value={body} onChange={(e) => setBody(e.target.value)} />
          </label>
          <div className="row between small secondary-text">
            <span>
              {edited ? 'Edited · ' : ''}
              {words} words
            </span>
            <span>AI drafts can get details wrong. Check names and papers before sending.</span>
          </div>
        </div>
      </div>

      <div className="card bar">
        <a className="btn" href={outlookLink(draft)} target="_blank" rel="noreferrer">
          Open in Outlook
        </a>
        <a className="btn secondary" href={mailtoLink(draft)}>
          Open in email app
        </a>
        <button className="btn ghost" type="button" onClick={copy}>
          {copied ? 'Copied' : 'Copy'}
        </button>
        <span className="spacer" />
        <span className="small secondary-text">
          Nothing is sent until you press send in your own email.
        </span>
      </div>
    </section>
  )
}
