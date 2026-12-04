"""Matches researchers to their OpenAlex author record and pulls their works."""

import json
import os
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from app.openalex.client import OpenAlexClient

UBC_ID = "https://openalex.org/I141945490"
MAX_WORKS = 100
RECENT_WORKS = 20
# an affiliation counts as current if OpenAlex saw it this recently
RECENT_YEARS = 2
AUTHOR_FIELDS = (
    "id,display_name,display_name_alternatives,orcid,works_count,"
    "last_known_institutions,affiliations"
)
WORK_FIELDS = "id,title,publication_year,doi,cited_by_count,topics,keywords,authorships"


def normalize(name: str) -> list[str]:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    for ch in ".,-":
        plain = plain.replace(ch, " ")
    return plain.lower().split()


def names_match(wanted: str, candidate: dict) -> bool:
    # same surname and a matching given name or initial
    want = normalize(wanted)
    if not want:
        return False
    for alt in [
        candidate["display_name"],
        *candidate.get("display_name_alternatives", []),
    ]:
        got = normalize(alt)
        if not got or got[-1] != want[-1]:
            continue
        if (
            got[0] == want[0]
            or got[0][0] == want[0][0]
            and min(len(got[0]), len(want[0])) == 1
        ):
            return True
    return False


def at_ubc(candidate: dict, this_year: int | None = None) -> bool:
    # current UBC only: last known institution, or a UBC affiliation seen recently,
    # so a former UBC student with the same name doesn't pass
    institutions = candidate.get("last_known_institutions") or []
    if any(i["id"] == UBC_ID for i in institutions):
        return True
    cutoff = (this_year or datetime.now(UTC).year) - RECENT_YEARS
    return any(
        a["institution"]["id"] == UBC_ID and max(a.get("years") or [0]) >= cutoff
        for a in candidate.get("affiliations") or []
    )


@dataclass
class Decision:
    status: str
    reason: str
    author: dict | None = None
    candidates: list[dict] = field(default_factory=list)


def decide(name: str, candidates: list[dict]) -> Decision:
    # only match when exactly one same-name candidate is at UBC, flag the rest
    named = [c for c in candidates if names_match(name, c)]
    ubc = [c for c in named if at_ubc(c)]
    if len(ubc) != 1:
        reason = (
            "no same-name author at UBC"
            if not ubc
            else "several same-name authors at UBC"
        )
        return Decision("review", reason, candidates=named)
    return Decision("matched", "unique same-name author at UBC", ubc[0], named)


def fetch_profile(client: OpenAlexClient, author: dict) -> dict:
    def works_by(sort: str, count: int) -> list[dict]:
        return client.get(
            "works",
            filter=f"author.id:{author['id']}",
            sort=sort,
            select=WORK_FIELDS,
            **{"per-page": count},
        )["results"]

    # most cited skew old, so also take the most recent for the prof page
    works = works_by("cited_by_count:desc", MAX_WORKS)
    seen = {w["id"] for w in works}
    works += [
        w
        for w in works_by("publication_date:desc", RECENT_WORKS)
        if w["id"] not in seen
    ]
    coauthors: dict[str, dict] = {}
    topics: dict[str, int] = {}
    keywords: dict[str, int] = {}
    for w in works:
        for a in w["authorships"]:
            ref = a["author"]
            if ref["id"] != author["id"]:
                entry = coauthors.setdefault(
                    ref["id"], {"name": ref["display_name"], "papers": 0}
                )
                entry["papers"] += 1
        for t in w.get("topics") or []:
            topics[t["display_name"]] = topics.get(t["display_name"], 0) + 1
        for k in w.get("keywords") or []:
            keywords[k["display_name"]] = keywords.get(k["display_name"], 0) + 1
    return {
        "papers": [
            {
                "openalex_id": w["id"],
                "title": w["title"],
                "year": w["publication_year"],
                "doi": w["doi"],
                "citations": w["cited_by_count"],
                # abstracts paused until the licence check (see Data Sources page)
            }
            for w in works
        ],
        "topics": sorted(topics, key=topics.get, reverse=True),
        "keywords": sorted(keywords, key=keywords.get, reverse=True),
        "coauthors": sorted(
            ({"id": i, **v} for i, v in coauthors.items()), key=lambda c: -c["papers"]
        ),
    }


def find_author(client: OpenAlexClient, prof: dict) -> Decision:
    name = (prof.get("full_name") or "").strip()
    if known_id := prof.get("openalex_id"):
        # a known id (e.g. fixed by hand after review) is fetched directly
        author = client.get(
            f"authors/{known_id.rsplit('/', 1)[-1]}", select=AUTHOR_FIELDS
        )
        return Decision("matched", "known openalex_id", author, [author])
    if not normalize(name):
        return Decision("review", "missing name")
    result = client.get(
        "authors",
        search=name,
        filter=f"affiliations.institution.id:{UBC_ID.rsplit('/', 1)[-1]}",
        select=AUTHOR_FIELDS,
        **{"per-page": 15},
    )
    return decide(name, result["results"])


def match_researcher(client: OpenAlexClient, prof: dict) -> dict:
    decision = find_author(client, prof)
    out = {
        "researcher_id": prof["id"],
        "full_name": prof.get("full_name"),
        "status": decision.status,
        "reason": decision.reason,
        "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    if decision.author:
        out.update(
            author_id=decision.author["id"],
            orcid=decision.author.get("orcid"),
            **fetch_profile(client, decision.author),
        )
    else:
        out["candidates"] = [
            {
                "id": c["id"],
                "name": c["display_name"],
                "orcid": c.get("orcid"),
                "works": c["works_count"],
                "at_ubc": at_ubc(c),
            }
            for c in decision.candidates
        ]
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: python -m app.openalex.match RESEARCHERS.json OUT.json")
        return 2
    mailto = os.environ.get("OPENALEX_MAILTO", "")
    if not mailto:
        print("set OPENALEX_MAILTO to a contact email (OpenAlex polite pool)")
        return 2
    client = OpenAlexClient(mailto, api_key=os.environ.get("OPENALEX_API_KEY"))
    profs = json.loads(Path(argv[1]).read_text())
    results = run(client, profs, Path(argv[2]))
    counts = {s: sum(r["status"] == s for r in results) for s in STATUSES}
    flagged = [r["full_name"] for r in results if r["status"] != "matched"]
    print(f"{counts}, check by hand: {flagged}")
    return 0


STATUSES = ("matched", "review", "error")


def run(client: OpenAlexClient, profs: list[dict], out_path: Path) -> list[dict]:
    # one bad prof doesn't stop the run, and the file is saved after each prof
    # so a crash at prof 80 keeps the first 79
    results = []
    for i, prof in enumerate(profs, 1):
        print(f"[{i}/{len(profs)}] {prof.get('full_name')}", end=" ... ", flush=True)
        try:
            results.append(match_researcher(client, prof))
        except Exception as err:  # noqa: BLE001
            results.append(
                {
                    "researcher_id": prof.get("id"),
                    "full_name": prof.get("full_name"),
                    "status": "error",
                    "reason": f"{type(err).__name__}: {err}",
                    "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
                }
            )
        print(results[-1]["status"], flush=True)
        out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    return results


if __name__ == "__main__":
    sys.exit(main(sys.argv))
