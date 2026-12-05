"""Prototype search with qmd (https://github.com/tobi/qmd).

Each professor is exported to a markdown file, qmd indexes the folder, and
search() turns a student profile into a qmd query. The rest of the app only
calls search(), so qmd can be swapped out after the demo.

    uv run python -m app.search.qmd_search index ../sample_data/researchers_sample.json
    uv run python -m app.search.qmd_search search "machine learning, robotics"
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

INDEX = "launchpad-profs"  # own qmd index, keeps it apart from anyone's notes
COLLECTION = "profs"
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROFS_DIR = BACKEND_DIR / "data" / "profs"
# qmd's Node script, run with `node` so it also works on Windows (npm's
# .bin/qmd.cmd shim there would cut our multi-line queries at the newline)
QMD_BIN = BACKEND_DIR / "node_modules" / "@tobilu" / "qmd" / "bin" / "qmd"
META_FILE = "_meta.json"  # id -> topics and paper titles, used for "why"
# ponytail: tuned by hand on the 10-prof sample (off-topic queries top out
# around 0.20, real matches 0.35+). Re-tune on full CS data with the RES-44 set.
MIN_VECTOR_SCORE = 0.3


def _qmd(*args: str) -> str:
    if not QMD_BIN.exists():
        raise RuntimeError("qmd is not installed: run `npm ci` in backend/")
    result = subprocess.run(
        ["node", str(QMD_BIN), "--index", INDEX, *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def _researcher_id(record: dict) -> str:
    return str(record.get("researcher_id") or record["id"])


def to_markdown(record: dict) -> str:
    """Facts only: name, title, department, groups, OpenAlex topics, paper titles."""
    lines = [f"# {record['full_name']}", ""]
    lines.append(
        ", ".join(x for x in (record.get("title"), record.get("department")) if x)
    )
    if record.get("research_groups"):
        lines.append("Research groups: " + "; ".join(record["research_groups"]))
    if record.get("topics"):
        lines += ["", "## Topics", *(f"- {t}" for t in record["topics"])]
    if record.get("papers"):
        lines += ["", "## Papers"]
        lines += [
            f"- {p['title']} ({p.get('year') or 'n.d.'})" for p in record["papers"]
        ]
    return "\n".join(lines) + "\n"


def export_profiles(records: list[dict], out_dir: Path = PROFS_DIR) -> None:
    """Write one markdown file per professor and drop files for removed ones."""
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = set()
    meta = {}
    for record in records:
        rid = _researcher_id(record)
        (out_dir / f"{rid}.md").write_text(to_markdown(record))
        keep.add(f"{rid}.md")
        meta[rid] = {
            "topics": record.get("topics") or [],
            "papers": [p["title"] for p in record.get("papers") or []],
        }
    for old in out_dir.glob("*.md"):
        if old.name not in keep:
            old.unlink()
    (out_dir / META_FILE).write_text(json.dumps(meta))


def reindex(out_dir: Path = PROFS_DIR) -> None:
    """Point qmd at this folder, then re-index and embed."""
    exists = COLLECTION in _qmd("collection", "list")
    # the index is shared by every checkout, so re-point it if it reads another one
    if exists and str(out_dir) not in _qmd("collection", "show", COLLECTION):
        _qmd("collection", "remove", COLLECTION)
        exists = False
    if not exists:
        _qmd("collection", "add", str(out_dir), "--name", COLLECTION)
    _qmd("update")
    _qmd("embed")


def build_query(profile: dict) -> str:
    """Interests and skills drive the match. "Looking for" (URA, RA...) says
    nothing about research, so it isn't used for ranking."""
    # Quotes, newlines and a leading "-" are qmd query syntax, so drop them.
    raw = [*profile.get("interests", []), *profile.get("skills", [])]
    terms = [re.sub(r'["\n\r]', " ", t).strip().lstrip("-").strip() for t in raw]
    terms = [t for t in terms if t]
    if not terms:
        raise ValueError("profile has no interests or skills to search with")
    # Typed query skips qmd's slow LLM query expansion. One lex line per term,
    # because a single lex line needs every word to match.
    lex = [f"lex: {t}" for t in terms]
    return "\n".join([*lex, f"vec: research on {', '.join(terms)}"])


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _covers(interest: str, text: str) -> bool:
    words = _words(interest)
    return bool(words) and words <= _words(text)


def _matched(hit: dict) -> tuple[list[str], bool]:
    """From qmd --explain: the profile terms whose keyword line found this prof,
    and whether the meaning-based line found it too."""
    contributions = hit.get("explain", {}).get("rrf", {}).get("contributions", [])
    keywords = [c["query"] for c in contributions if c.get("queryType") == "lex"]
    by_meaning = any(c.get("queryType") == "vec" for c in contributions)
    return keywords, by_meaning


def why(
    profile: dict,
    meta: dict,
    keywords: list[str] | None = None,
    by_meaning: bool = False,
) -> str:
    """One line, facts only. Exact overlap with their topics or paper titles
    first, then what qmd says it matched on (keyword or meaning)."""
    interests = [i.strip() for i in profile.get("interests", []) if i.strip()]
    shared = [i for i in interests if any(_covers(i, t) for t in meta["topics"])]
    if shared:
        return "Shares your interest in " + " and ".join(shared[:2]) + "."
    for interest in interests:
        paper = next((p for p in meta["papers"] if _covers(interest, p)), None)
        if paper:
            return f'Has published on {interest}, e.g. "{paper}".'
    main = f" Their main topic: {meta['topics'][0]}." if meta["topics"] else ""
    if keywords:
        also = ", and close in meaning to your interests" if by_meaning else ""
        return f"Keyword match on {' and '.join(keywords[:2])}{also}.{main}"
    if by_meaning:
        yours = (
            f"your interest in {interests[0]}"
            if len(interests) == 1
            else ("your interests")
        )
        return f"Close in meaning to {yours}.{main}"
    if meta["topics"]:
        return f"Works on {meta['topics'][0]}, which is close to your interests."
    return "Research overlaps with the interests and skills in your profile."


def evidence(profile: dict, prof: dict, max_papers: int = 3) -> dict:
    """What a result card shows: interests that appear in the prof's topics, and
    their newest papers whose titles mention one of the interests."""
    interests = [i.strip() for i in profile.get("interests", []) if i.strip()]
    topics = prof.get("topics") or []
    papers = sorted(
        prof.get("papers") or [], key=lambda p: p.get("year") or 0, reverse=True
    )
    related = [
        p for p in papers if any(_covers(i, p.get("title") or "") for i in interests)
    ]
    return {
        "shared_topics": [i for i in interests if any(_covers(i, t) for t in topics)],
        "related_papers": [
            {k: p.get(k) for k in ("title", "year", "doi")}
            for p in related[:max_papers]
        ],
        "related_paper_count": len(related),
    }


def _relevant(hit: dict) -> bool:
    """qmd always returns the closest docs, even for an off-topic profile.
    Keep a hit only if it matched a keyword or is semantically close enough."""
    scores = hit.get("explain", {})
    return (
        bool(scores.get("ftsScores"))
        or max(scores.get("vectorScores") or [0]) >= MIN_VECTOR_SCORE
    )


def search(profile: dict, limit: int = 10) -> list[dict]:
    """Student profile in, ranked professors out: [{researcher_id, score, why}]."""
    out = _qmd(
        "query", build_query(profile), "--json", "--no-rerank", "--explain",
        "-n", str(limit), "-c", COLLECTION,
    )  # fmt: skip
    meta = json.loads((PROFS_DIR / META_FILE).read_text())
    hits = json.loads(out) if out.strip().startswith("[") else []
    results = []
    for hit in filter(_relevant, hits):
        # file looks like "qmd://profs/<id>.md?index=launchpad-profs"
        rid = hit["file"].split("?")[0].rsplit("/", 1)[-1].removesuffix(".md")
        if rid in meta:
            keywords, by_meaning = _matched(hit)
            results.append(
                {
                    "researcher_id": rid,
                    "score": hit["score"],
                    "why": why(profile, meta[rid], keywords, by_meaning),
                }
            )
    return results


def main(argv: list[str]) -> None:
    if len(argv) == 2 and argv[0] == "index":
        export_profiles(json.loads(Path(argv[1]).read_text()))
        reindex()
        print(f"indexed into {PROFS_DIR}")
    elif len(argv) == 2 and argv[0] == "search":
        profile = {"interests": [t.strip() for t in argv[1].split(",") if t.strip()]}
        for r in search(profile):
            print(f"{r['score']:.3f}  {r['researcher_id']}  {r['why']}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
