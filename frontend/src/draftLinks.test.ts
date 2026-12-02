import { describe, expect, it } from 'vitest'
import { mailtoLink, outlookLink } from './draftLinks'

const draft = { to: 'prof@cs.ubc.ca', subject: 'Hi & hello', body: 'Line 1\nLine 2' }

describe('draft links', () => {
  it('encodes the subject and body for mailto', () => {
    expect(mailtoLink(draft)).toBe(
      'mailto:prof%40cs.ubc.ca?subject=Hi%20%26%20hello&body=Line%201%0ALine%202',
    )
  })

  it('builds an Outlook web compose link with spaces as %20', () => {
    const link = outlookLink(draft)
    expect(link.startsWith('https://outlook.office.com/mail/deeplink/compose?')).toBe(true)
    expect(link).toContain('subject=Hi%20%26%20hello')
    expect(link).not.toContain('+')
  })
})
