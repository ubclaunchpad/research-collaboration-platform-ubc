"""Joins the CS listing and OpenAlex matches into rows for Supabase and qmd.

    cd backend
    uv run python -m app.load LISTING.json [MATCHES.json] [--qmd-out FILE] [--apply]

Without --apply it only prints a summary and writes the qmd export, using the
listing id (e.g. "meghan-allen") as researcher_id. With --apply it writes to the
live tables (researchers, papers, researcher_papers, labs, researcher_labs) and
the qmd export uses the database researcher_id instead. Re-runs update rows,
matched by researchers.website, papers.openalex_id and labs.lab_name.
"""

import argparse
import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

MAX_TOPICS = 15
CHUNK = 100


def build(listing: list[dict], matches: list[dict]) -> list[dict]:
    """One record per prof: the researchers row plus papers and groups."""
    by_id = {m["researcher_id"]: m for m in matches if m.get("status") == "matched"}
    records = []
    for prof in listing:
        match = by_id.get(prof["id"], {})
        topics = match.get("topics", [])[:MAX_TOPICS]
        row = {
            "full_name": prof["full_name"],
            "title": prof.get("title"),
            "department": prof.get("department"),
            # one email column, the listing's own UBC address comes first
            "email": (prof.get("emails") or [None])[0],
            "website": prof["profile_url"],
            "research_topics": "; ".join(topics) or None,
            "openalex_id": match.get("author_id"),
            "orcid": match.get("orcid"),
            "last_crawled": match.get("fetched_at"),
            "sources": ["ubc_dept_listing", *(["openalex"] if match else [])],
        }
        papers = [
            {
                "openalex_id": p["openalex_id"],
                "doi": p.get("doi"),
                "title": p["title"],
                "publication_year": p.get("year"),
                "sources": ["openalex"],
                "last_crawled": match.get("fetched_at"),
                # abstracts stay empty until the licence check
            }
            for p in match.get("papers", [])
            if p.get("openalex_id") and p.get("title")
        ]
        records.append(
            {
                "slug": prof["id"],
                "row": row,
                "topics": topics,
                "papers": papers,
                "groups": prof.get("lab_names", []),
            }
        )
    return records


def qmd_export(records: list[dict], ids: dict[str, int] | None = None) -> list[dict]:
    """The shape app/search/qmd_search.py indexes."""
    return [
        {
            "researcher_id": str((ids or {}).get(r["slug"], r["slug"])),
            "full_name": r["row"]["full_name"],
            "title": r["row"]["title"],
            "department": r["row"]["department"],
            "email": r["row"]["email"],
            "profile_url": r["row"]["website"],
            "research_groups": r["groups"],
            "topics": r["topics"],
            "papers": [
                {"title": p["title"], "year": p["publication_year"], "doi": p["doi"]}
                for p in r["papers"]
            ],
        }
        for r in records
    ]


def chunks(items: list, size: int = CHUNK):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def in_filter(values) -> str:
    quoted = ",".join('"' + str(v).replace('"', '\\"') + '"' for v in values)
    return f"in.({quoted})"


class Supabase:
    """Minimal PostgREST calls, with the service key from backend/.env."""

    def __init__(self, url: str, key: str, transport=None):
        self.http = httpx.Client(
            base_url=f"{url.rstrip('/')}/rest/v1",
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
            timeout=30,
            transport=transport,
        )

    def select(self, table: str, columns: str, **filters: str) -> list[dict]:
        res = self.http.get(f"/{table}", params={"select": columns, **filters})
        res.raise_for_status()
        return res.json()

    def insert(self, table: str, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        res = self.http.post(
            f"/{table}", json=rows, headers={"Prefer": "return=representation"}
        )
        res.raise_for_status()
        return res.json()

    def update(self, table: str, row: dict, **filters: str) -> None:
        self.http.patch(f"/{table}", json=row, params=filters).raise_for_status()


def lookup(db: Supabase, table: str, key: str, id_col: str, values) -> dict:
    found = {}
    for part in chunks(sorted(set(values))):
        for row in db.select(table, f"{id_col},{key}", **{key: in_filter(part)}):
            found[row[key]] = row[id_col]
    return found


def link_rows(db: Supabase, table: str, other: str, pairs: set[tuple]) -> None:
    # the link tables have no unique key, so skip pairs that already exist
    have = set()
    for part in chunks(sorted({rid for rid, _ in pairs})):
        rows = db.select(table, f"researcher_id,{other}", researcher_id=in_filter(part))
        have |= {(row["researcher_id"], row[other]) for row in rows}
    new = [{"researcher_id": a, other: b} for a, b in sorted(pairs - have)]
    for part in chunks(new):
        db.insert(table, part)


def apply(db: Supabase, records: list[dict]) -> dict[str, int]:
    """Writes records to Supabase, returns listing id -> researcher_id."""
    # researchers, matched by profile link
    sites = [r["row"]["website"] for r in records]
    existing = lookup(db, "researchers", "website", "researcher_id", sites)
    for r in records:
        if rid := existing.get(r["row"]["website"]):
            db.update("researchers", r["row"], researcher_id=f"eq.{rid}")
    new = [r["row"] for r in records if r["row"]["website"] not in existing]
    for part in chunks(new):
        for row in db.insert("researchers", part):
            existing[row["website"]] = row["researcher_id"]
    ids = {r["slug"]: existing[r["row"]["website"]] for r in records}

    # papers, matched by OpenAlex work id, then the researcher links
    papers = {p["openalex_id"]: p for r in records for p in r["papers"]}
    paper_ids = lookup(db, "papers", "openalex_id", "id", papers)
    for part in chunks([p for k, p in papers.items() if k not in paper_ids]):
        for row in db.insert("papers", part):
            paper_ids[row["openalex_id"]] = row["id"]
    pairs = {
        (ids[r["slug"]], paper_ids[p["openalex_id"]])
        for r in records
        for p in r["papers"]
    }
    link_rows(db, "researcher_papers", "paper_id", pairs)

    # research groups from the listing go in labs, without a PI
    groups = {g for r in records for g in r["groups"]}
    lab_ids = lookup(db, "labs", "lab_name", "lab_id", groups)
    for part in chunks([{"lab_name": g} for g in sorted(groups - lab_ids.keys())]):
        for row in db.insert("labs", part):
            lab_ids[row["lab_name"]] = row["lab_id"]
    pairs = {(ids[r["slug"]], lab_ids[g]) for r in records for g in r["groups"]}
    link_rows(db, "researcher_labs", "lab_id", pairs)
    return ids


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("listing", type=Path)
    args.add_argument("matches", type=Path, nargs="?")
    args.add_argument("--qmd-out", type=Path, default=Path("researchers_qmd.json"))
    args.add_argument("--apply", action="store_true", help="write to Supabase")
    opts = args.parse_args()

    listing = json.loads(opts.listing.read_text())
    matches = json.loads(opts.matches.read_text()) if opts.matches else []
    records = build(listing, matches)
    with_openalex = sum(bool(r["row"]["openalex_id"]) for r in records)
    print(
        f"{len(records)} profs, {with_openalex} with OpenAlex data, "
        f"{sum(len(r['papers']) for r in records)} papers"
    )

    ids = None
    if opts.apply:
        load_dotenv()
        db = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])
        ids = apply(db, records)
        print(f"wrote {len(ids)} researchers to Supabase")
    opts.qmd_out.write_text(
        json.dumps(qmd_export(records, ids), indent=2, ensure_ascii=False) + "\n"
    )
    print(f"qmd export: {opts.qmd_out}")


if __name__ == "__main__":
    main()
