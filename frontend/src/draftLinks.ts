import type { Draft } from './api'

// "Open in Outlook" uses Outlook on the web (UBC students' mail); "email app"
// uses mailto:, which some clients cut off around 2,000 characters, so Copy
// is always there as a fallback. We never send anything ourselves.
export function outlookLink({ to, subject, body }: Draft): string {
  const q = new URLSearchParams({ to: to ?? '', subject, body })
  return `https://outlook.office.com/mail/deeplink/compose?${q.toString().replace(/\+/g, '%20')}`
}

export function mailtoLink({ to, subject, body }: Draft): string {
  const enc = encodeURIComponent
  return `mailto:${enc(to ?? '')}?subject=${enc(subject)}&body=${enc(body)}`
}
