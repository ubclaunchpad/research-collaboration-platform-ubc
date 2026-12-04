// Talks to the backend (RES-90, RES-91). With VITE_USE_FAKE_API=true, or no
// Supabase settings, it answers from the 10 sample researchers instead, so the
// screens can be built and demoed without the backend running.
import sample from '../../sample_data/researchers_sample.json'
import { getToken } from './auth'

export type LookingFor = 'URA' | 'RA' | 'directed_studies'

export type Profile = {
  full_name: string | null
  program: string | null
  year: number | null
  interests: string[]
  skills: string[]
  looking_for: LookingFor[]
}

export type Match = {
  researcher_id: string
  full_name: string
  title?: string | null
  department: string | null
  labs?: string[]
  score: number
  why: string
  topics: string[]
  // evidence for the result card (interests found in their topics, papers on them)
  shared_topics?: string[]
  related_papers?: Paper[]
  related_paper_count?: number
}

export type Paper = { title: string; year: number | null; doi: string | null }

export type Researcher = {
  researcher_id: string
  full_name: string
  title: string | null
  department: string | null
  email: string | null
  profile_url: string | null
  personal_page?: string | null
  topics: string[]
  recent_papers: Paper[]
  labs: string[]
}

export type Draft = { to: string | null; subject: string; body: string }

export const EMPTY_PROFILE: Profile = {
  full_name: null,
  program: null,
  year: null,
  interests: [],
  skills: [],
  looking_for: [],
}

export const USE_FAKE_API =
  import.meta.env.VITE_USE_FAKE_API === 'true' || !import.meta.env.VITE_SUPABASE_URL

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const token = await getToken()
  const res = await fetch(`/api${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) {
    const detail = await res.json().then((d) => d.detail, () => null)
    throw new Error(typeof detail === 'string' ? detail : `Request failed (${res.status})`)
  }
  return res.json()
}

// ---- fake backend -------------------------------------------------------

type SampleProf = (typeof sample)[number] & { topics?: string[]; email?: string }

let fakeProfile: Profile = EMPTY_PROFILE
const pause = () => new Promise((r) => setTimeout(r, 300)) // shows loading states

function fakeResearcher(id: string): Researcher {
  const p = (sample as SampleProf[]).find((r) => String(r.id) === id)
  if (!p) throw new Error('Professor not found')
  const papers = [...p.papers].sort((a, b) => (b.year ?? 0) - (a.year ?? 0))
  return {
    researcher_id: String(p.id),
    full_name: p.full_name,
    title: p.title,
    department: p.department,
    email: p.email ?? null,
    profile_url: p.profile_url,
    personal_page: p.personal_page || null,
    topics: p.topics ?? [],
    recent_papers: papers.slice(0, 5).map(({ title, year, doi }) => ({ title, year, doi })),
    labs: p.research_groups,
  }
}

function fakeSearch(profile: Profile): Match[] {
  const terms = [...profile.interests, ...profile.skills].map((t) => t.toLowerCase())
  if (terms.length === 0) throw new Error('Add interests or skills to your profile first')
  return (sample as SampleProf[])
    .map((p) => {
      const text = [...p.research_groups, ...p.papers.map((x) => x.title)].join(' ').toLowerCase()
      const hit = terms.find((t) => t.split(/\s+/).some((w) => w.length > 2 && text.includes(w)))
      return { p, hit }
    })
    .filter((x) => x.hit)
    .map(({ p, hit }, i) => {
      // same rule as the backend: every word of the interest appears in the text
      const covers = (interest: string, text: string) =>
        interest.toLowerCase().split(/\s+/).every((w) => text.toLowerCase().includes(w))
      const related = [...p.papers]
        .sort((a, b) => (b.year ?? 0) - (a.year ?? 0))
        .filter((x) => profile.interests.some((t) => covers(t, x.title)))
      return {
        researcher_id: String(p.id),
        full_name: p.full_name,
        title: p.title,
        department: p.department,
        labs: p.research_groups,
        score: 1 / (i + 1),
        why: `Their research groups or papers mention ${hit}.`,
        topics: p.topics ?? [],
        shared_topics: profile.interests.filter((t) => (p.topics ?? []).some((x) => covers(t, x))),
        related_papers: related.slice(0, 3).map(({ title, year, doi }) => ({ title, year, doi })),
        related_paper_count: related.length,
      }
    })
    .slice(0, 10)
}

function fakeDraft(id: string): Draft {
  const prof = fakeResearcher(id)
  const me = fakeProfile
  const paper = prof.recent_papers[0]?.title
  const body = [
    `Dear ${prof.title?.includes('Professor') ? 'Professor' : 'Dr.'} ${prof.full_name.split(' ').at(-1)},`,
    '',
    `My name is ${me.full_name ?? '[your name]'}, a year ${me.year ?? '[year]'} ${me.program ?? '[program]'} student at UBC. ` +
      `I'm interested in ${me.interests.join(' and ') || '[your interests]'}` +
      (paper ? `, and I'd love to learn more about your work on "${paper}".` : '.'),
    '',
    'Would you be open to a short chat about research opportunities in your group?',
    '',
    'Thank you for your time,',
    me.full_name ?? '[your name]',
  ].join('\n')
  return { to: prof.email, subject: `Undergraduate research in ${prof.labs[0] ?? 'your group'}`, body }
}

// ---- what the screens call ---------------------------------------------

export async function getProfile(): Promise<Profile> {
  if (!USE_FAKE_API) return call('GET', '/me/profile')
  await pause()
  return fakeProfile
}

export async function saveProfile(profile: Profile): Promise<Profile> {
  if (!USE_FAKE_API) return call('PUT', '/me/profile', profile)
  await pause()
  fakeProfile = profile
  return profile
}

export async function searchMatches(): Promise<Match[]> {
  if (!USE_FAKE_API) return call('POST', '/search')
  await pause()
  return fakeSearch(fakeProfile)
}

export async function getResearcher(id: string): Promise<Researcher> {
  if (!USE_FAKE_API) return call('GET', `/researchers/${encodeURIComponent(id)}`)
  await pause()
  return fakeResearcher(id)
}

export async function createDraft(id: string): Promise<Draft> {
  if (!USE_FAKE_API) return call('POST', '/drafts', { researcher_id: id })
  await pause()
  return fakeDraft(id)
}
