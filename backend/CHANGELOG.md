# Changelog

## 0.2.0 - 2026-12-02 (demo)

Prototype build for the Dec 5 demo.

- Add Supabase Auth JWT verification (`app/auth.py`) and a `GET /me` endpoint that returns the logged-in user.
- Add database trigger restricting sign-ups to UBC email addresses (`supabase/migrations/`).
- Add main scraper and CS website parser (`app/crawler/`)
- Add OpenAlex matcher (`app/openalex/`) that links each researcher to their OpenAlex author record and pulls papers, topics, keywords and co-authors; unsure matches are flagged for review.
- Add shared async HTTP client (`app/http_client.py`) with per-source rate limits, retries on 429/5xx and network errors, and a raw response cache under `data/raw/<source>/` that refetches after `max_age_days`; add `SourceAdapter` interface and a department listing adapter (`app/sources/`).
- Add loader (`app/load.py`) that joins the CS listing with OpenAlex matches into Supabase rows (researchers, papers, labs and their links) and exports profs for qmd search. Writes only with `--apply`.
- Scraper skips role addresses (e.g. `info@`, `head@`), keeps only UBC emails and drops duplicates.
- Add match test set and scoring script (`test_set/`).
- OpenAlex matcher sends `OPENALEX_API_KEY` when set (requests without a key share a small daily budget) and prints progress per prof.
- qmd search: `reindex()` re-points the qmd collection when it reads another checkout.
- Add `run.sh`: listing, OpenAlex matches, joined file and qmd index in one local run (never writes to Supabase).
- Add `POST /drafts` (`app/drafts.py`): an editable first email to a prof, written by a free OpenRouter model from the student's profile and the prof's OpenAlex topics and recent papers only. Falls back to a template draft when `OPENROUTER_API_KEY` is missing or the call fails. Drafts are never sent or saved.
- qmd export from the loader now includes prof email, UBC profile link and paper DOIs, so drafts have a `to` address and the prof page has its links.
- `POST /search` matches include `labs`, `shared_topics`, `related_papers` (newest 3) and `related_paper_count` for the result cards. Tests always use the sample researchers, whatever `RESEARCHERS_FILE` is set to.
- "Why this matched" uses qmd's `--explain` output when there is no exact topic or paper overlap: it names the interests that matched by keyword, and says when the match is by meaning only, plus the prof's main topic.

## 0.1.0 - 2026-10-03

- Initial project setup.
