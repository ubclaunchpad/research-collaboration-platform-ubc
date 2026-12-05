# BM25 professor ranking

This module provides the keyword baseline for hybrid search. The merge step can
call `rank_professors_bm25()` with a student profile and a list of professor
records. It returns the records in order, with one explanation sentence
per result.

## Run with the RES-25 sample

From `backend/`, run this Python example.

```python
import json
from pathlib import Path

from app.search.ranking import rank_professors_bm25

sample = Path("../sample_data/researchers_sample.json")
researchers = json.loads(sample.read_text(encoding="utf-8"))
student = {"interest": ["Machine Learning", "Robotics"]}

for match in rank_professors_bm25(student, researchers)[:5]:
    print(match["professor"]["full_name"], match["score"], match["explanation"])
```

The student supplies a list of strings in `interest`. The ranker reads
`research_groups` and optional `papers` from each professor record. An empty
query or a collection with no searchable research groups returns an empty list.

## How the score works

The ranker treats each professor’s research groups as one document. It
lowercases the text and splits on punctuation and whitespace, so `AI/ML` becomes
`ai` and `ml`. It calculates a BM25 contribution for each distinct student
keyword and adds those contributions for each professor.

Matching a rarer word across the collection contributes more. Repeating a word
within one professor’s document helps up to a point, and BM25 adjusts for
document length. The score is used to order professors within the current search.
Professors with no matched keywords receive zero.

## Why this match

The explanation uses the keyword with the largest positive contribution and
names the research group where it matched. If a paper title in the supplied
record also contains that keyword, the sentence cites the title as supporting
evidence.

For the bm25 formula, visit website https://en.wikipedia.org/wiki/Okapi_BM25 

## Tests

From `backend/`:

```bash
uv run --locked pytest -q tests/test_ranking.py
```
