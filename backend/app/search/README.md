# Prototype search (qmd)

For the demo, search runs on [qmd](https://github.com/tobi/qmd): keyword (BM25) plus meaning-based (vector) search, fused with RRF. The rest of the app only calls one function, so qmd can be replaced after the demo:

```python
from app.search.qmd_search import search

search({"interests": ["human-computer interaction"], "skills": ["Python"]}, limit=10)
# [{"researcher_id": "4", "score": 1.0, "why": "Shares your interest in ..."}, ...]
```

## Setup

Needs Node 22 or newer (`node -v`). qmd is pinned in `backend/package.json`, so everyone gets the same version. From `backend/`:

```sh
npm ci
```

The first index downloads qmd's local models (about 2 GB, once). Nothing is sent to an outside API.

## Index professors

Run from `backend/`. The input is a JSON list of professors (same shape as `sample_data/researchers_sample.json`, plus `topics` from OpenAlex when available).

```sh
uv run python -m app.search.qmd_search index ../sample_data/researchers_sample.json
```

This writes one markdown file per professor to `backend/data/profs/` (gitignored), then runs `qmd update` and `qmd embed`. Run it again after every data load. Professors that are no longer in the input are removed.

Each file has facts only: name, title, department, research groups, OpenAlex topics and paper titles. No abstracts and no text from UBC pages.

## Try a search

```sh
uv run python -m app.search.qmd_search search "human-computer interaction, accessibility"
```

## How it works

- The profile's interests and skills become one typed query: a `lex:` line per interest or skill plus one `vec:` line. Typed lines skip qmd's slow LLM query expansion. "Looking for" (URA, RA, directed studies) is not used for ranking.
- `qmd query --json --no-rerank --explain` returns the closest professors. A result is kept only if it matched a keyword or its vector similarity is at least `MIN_VECTOR_SCORE` (0.3), so an off-topic profile gets no matches instead of random ones.
- `score` is qmd's rank-based score (1.0 for the top result), so use it for ordering, not as a percentage.
- "Why this matched" is rule-based, no LLM. In order: an interest that appears in the prof's OpenAlex topics, then in a paper title (every word of the interest must appear). If neither, it uses qmd's `--explain` output: the interests whose keyword line matched, and whether the meaning-based line matched too, plus the prof's main topic.
- `evidence(profile, prof)` gives the result card its shared topics and newest related papers (same word rule). `POST /search` adds them to each match.
- qmd uses its own index (`--index launchpad-profs`), so it never mixes with other qmd collections on your machine.
