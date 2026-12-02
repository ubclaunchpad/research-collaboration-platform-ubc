import { useState } from 'react'
import { createDraft, type Draft as D } from '../api'
import { mailtoLink, outlookLink } from '../draftLinks'
import { useLoad } from '../useLoad'
import { ErrorBox } from './states'

export function Draft({ id }: { id: string }) {
  const { data, error, loading, retry } = useLoad(() => createDraft(id), [id])
  if (loading)
    return (
      <p className="muted" role="status">
        Writing a draft from your profile and their papers…
      </p>
    )
  if (error || !data) return <ErrorBox message={error} retry={retry} />
  return <DraftEditor initial={data} id={id} />
}

function DraftEditor({ initial, id }: { initial: D; id: string }) {
  const [subject, setSubject] = useState(initial.subject)
  const [body, setBody] = useState(initial.body)
  const [copied, setCopied] = useState(false)
  const draft = { to: initial.to, subject, body }

  async function copy() {
    await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`)
    setCopied(true)
  }

  return (
    <section className="card form">
      <a href={`#/prof/${id}`}>← Back to professor</a>
      <h1>Your draft</h1>
      <p className="muted">
        Written by AI from your profile and the professor's papers. Check names and papers before
        sending. Nothing is sent until you send it from your own email.
      </p>
      <label>
        To
        <input value={initial.to ?? ''} readOnly placeholder="No email on file" />
      </label>
      <label>
        Subject
        <input value={subject} onChange={(e) => setSubject(e.target.value)} />
      </label>
      <label>
        Message
        <textarea rows={14} value={body} onChange={(e) => setBody(e.target.value)} />
      </label>
      <div className="row">
        <a className="button" href={outlookLink(draft)} target="_blank" rel="noreferrer">
          Open in Outlook
        </a>
        <a className="button secondary" href={mailtoLink(draft)}>
          Open in email app
        </a>
        <button className="secondary" type="button" onClick={copy}>
          Copy
        </button>
      </div>
      {copied && <p className="muted">Copied. Paste it into a new email.</p>}
    </section>
  )
}
