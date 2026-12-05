# Changelog

## Unreleased

- Add Supabase Auth JWT verification (`app/auth.py`) and a `GET /me` endpoint that returns the logged-in user.
- Add database trigger restricting sign-ups to UBC email addresses (`supabase/migrations/`).
- Add main scraper and CS website parser (`app/crawler/`)

- Add BM25 keyword search engine (`app/search/bm25.py`)
- Add ranking system with BM25 engine (``). Result provides a ranking of matching professors with name, score 
  and an one sentence reasoning.

## 0.1.0 - 2026-10-03

- Initial project setup.
