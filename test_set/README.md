# Match test set

100 student and professor pairs used to score every version of search against the same yardstick: 10 made-up students, each paired with all 10 researchers in `sample_data/` (RES-25). Everything we know about the professors comes from OpenAlex only.

## What a good match is

A good match is a professor this student would reasonably email. The professor's published work overlaps with what the student wants to work on, and the student's skills could help with it. Judge on research topic first and skills second. Being at UBC, being well known, or sharing a word that means something different does not count.

## Grades

Each pair gets a grade from 1 to 5:

| Grade | Meaning | Example |
|---|---|---|
| 5 | Core topic match and the skills fit. Search must show this prof | S01 and Caroline Lemieux (automatic bug finding, fuzzing) |
| 4 | Strong topic overlap, skills partly fit | |
| 3 | Nearby area, the student could still reasonably email them | S01 and Ivan Beschastnikh (debugging, but in distributed systems) |
| 2 | Shared words but a different field | |
| 1 | Unrelated | S01 and Karon MacLean (haptics) |

Only a 5 counts as good: these are the profs search has to find. Most students should have at least one 5. One or two students should have no 5 on purpose, to check search still puts the best available prof first.

## The score

`score.py` computes both numbers from `final_rating`:

- **NDCG@5 (main score).** Uses the full 1 to 5 grades and rewards putting the best profs first.
- **Recall@5 (check).** Share of a student's 5s that appear in the top 5. Students with no 5 are skipped for recall (it would be 0 divided by 0) but kept for NDCG.
- **Median seconds per search.**

First pilot targets:

| Measure | Target | Random ordering |
|---|---|---|
| NDCG@5 | at least 0.7 | _fill in from `python test_set/score.py` once rated_ |
| Recall@5 | at least 80% | _same_ |
| Median time per search | 3 seconds or less | |

With only 10 professors a random ordering already scores well on NDCG@5, so always compare against the random baseline. We revisit the targets once we see it.

    python test_set/score.py                 # random baseline
    python test_set/score.py rankings.json   # {"S01": ["9", "6", ...], ...}
    python test_set/score.py --check         # self-check of the maths

## pairs.csv

One row per pair, 100 rows.

| Column | Meaning |
|---|---|
| `pair_id` | `<student_id>-R<researcher_id>`, e.g. `S01-R09` |
| `student_id` | Made-up student, `S01` to `S10` |
| `student_major` | Major of the student |
| `student_interests` | What the student wants to work on |
| `student_skills` | Skills the student has |
| `researcher_id` | The `id` field in `sample_data/researchers_sample.json` (same value as the `researcher_id` column in `researchers.csv`) |
| `researcher_name` | Professor name |
| `openalex_id` | Author id in OpenAlex |
| `researcher_topics` | Top 5 OpenAlex topics of the professor, separated by `; ` |
| `researcher_keywords` | Top 5 OpenAlex keywords of the professor, separated by `; ` |
| `rater_1`, `rater_2` | Grade 1 to 5, from two people who rate on their own |
| `final_rating` | The agreed grade |
| `settled_note` | How a disagreement was settled |

The topics and keywords here are the same OpenAlex fields search sees. A high score means search ranks well on that data, not that it "understands" the students.

## Rating

Two team members grade every pair first, without seeing each other's answer. Where they differ they talk it through and write the outcome in `settled_note`. Volunteers re-rate later (RES-34, RES-74).

The rating columns are empty until the raters fill them in.

## Known rough edges

- Only 10 professors, so this checks ranking at a small scale.
- Topics and keywords for Kevin Leyton-Brown and Laks Lakshmanan come from their main OpenAlex record. OpenAlex splits each of them into two records.
- `researcher_id` and the professor list come from `sample_data/` (merged in #18).
