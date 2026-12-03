import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import App from './App'

afterEach(() => {
  cleanup()
  sessionStorage.clear()
  window.location.hash = ''
})

// No Supabase settings in tests, so the app runs on the fake API.
describe('demo flow on the fake API', () => {
  it('rejects a non-UBC email', async () => {
    render(<App />)
    fireEvent.change(await screen.findByLabelText('UBC email'), {
      target: { value: 'someone@gmail.com' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))
    expect(await screen.findByText('Use your UBC email address.')).toBeTruthy()
  })

  it('signs in, saves a profile and shows matches', async () => {
    render(<App />)
    fireEvent.change(await screen.findByLabelText('UBC email'), {
      target: { value: 'jordan@student.ubc.ca' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))

    fireEvent.change(await screen.findByLabelText('Full name *'), {
      target: { value: 'Jordan Lee' },
    })
    fireEvent.change(screen.getByLabelText('Year of study *'), { target: { value: '3' } })
    fireEvent.change(screen.getByLabelText(/Research interests/), {
      target: { value: 'machine learning' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'URA' }))
    fireEvent.click(screen.getByRole('button', { name: 'Save & continue' }))

    expect(await screen.findByRole('heading', { name: 'Find your next research connection' }, { timeout: 3000 })).toBeTruthy()
    expect((await screen.findAllByText(/Why this matched/, {}, { timeout: 3000 })).length).toBeGreaterThan(0)
  })
})
