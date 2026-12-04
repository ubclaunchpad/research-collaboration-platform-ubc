// Sign-in with a one-time link sent to a UBC email (Supabase Auth, RES-10).
// In fake mode there is no email: entering a UBC address signs you straight in.
import { createClient, type SupabaseClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY
const fake = import.meta.env.VITE_USE_FAKE_API === 'true' || !url

const supabase: SupabaseClient | null = fake ? null : createClient(url, key)
const FAKE_KEY = 'fake-session-email'

export const isUbcEmail = (email: string) => /@([a-z0-9-]+\.)*ubc\.ca$/i.test(email.trim())

export async function getToken(): Promise<string | null> {
  if (!supabase) return null
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token ?? null
}

export async function getEmail(): Promise<string | null> {
  if (!supabase) return sessionStorage.getItem(FAKE_KEY)
  const { data } = await supabase.auth.getSession()
  return data.session?.user.email ?? null
}

/** Returns true when signed in straight away (fake mode), false when a link was emailed. */
export async function sendSignInLink(email: string): Promise<boolean> {
  if (!supabase) {
    sessionStorage.setItem(FAKE_KEY, email.trim())
    return true
  }
  const { error } = await supabase.auth.signInWithOtp({
    email: email.trim(),
    options: { emailRedirectTo: window.location.origin },
  })
  if (error) throw new Error(error.message)
  return false
}

/** The code from the same email. Works even when a mail scanner used up the link. */
export async function verifyCode(email: string, code: string): Promise<void> {
  if (!supabase) return
  const { error } = await supabase.auth.verifyOtp({
    email: email.trim(),
    token: code.trim(),
    type: 'email',
  })
  if (error) throw new Error(error.message)
}

export async function signOut(): Promise<void> {
  if (!supabase) sessionStorage.removeItem(FAKE_KEY)
  else await supabase.auth.signOut()
}

export function onSignInChange(callback: () => void): () => void {
  if (!supabase) return () => {}
  const { data } = supabase.auth.onAuthStateChange(() => callback())
  return () => data.subscription.unsubscribe()
}
