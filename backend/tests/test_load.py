import json

import httpx

from app.load import Supabase, apply, build, qmd_export

LISTING = [
    {
        "id": "jane-doe",
        "full_name": "Jane Doe",
        "title": "Professor",
        "department": "Computer Science",
        "profile_url": "https://www.cs.ubc.ca/people/jane-doe",
        "emails": ["jdoe@cs.ubc.ca", "jane.doe@ubc.ca"],
        "lab_names": ["Systems"],
    },
    {
        "id": "no-match",
        "full_name": "No Match",
        "title": "Lecturer",
        "department": "Computer Science",
        "profile_url": "https://www.cs.ubc.ca/people/no-match",
        "emails": [],
        "lab_names": [],
    },
]
MATCHES = [
    {
        "researcher_id": "jane-doe",
        "status": "matched",
        "author_id": "https://openalex.org/A1",
        "orcid": None,
        "fetched_at": "2026-12-02T10:00:00+00:00",
        "topics": ["Fuzzing", "Testing"],
        "papers": [
            {"openalex_id": "https://openalex.org/W1", "title": "P1", "year": 2024},
            {"openalex_id": None, "title": "no id, skipped", "year": 2020},
        ],
    },
    {"researcher_id": "no-match", "status": "review", "reason": "x"},
]


def test_build_maps_listing_and_openalex_to_live_columns():
    jane, other = build(LISTING, MATCHES)
    assert jane["row"]["email"] == "jdoe@cs.ubc.ca"
    assert jane["row"]["website"] == "https://www.cs.ubc.ca/people/jane-doe"
    assert jane["row"]["research_topics"] == "Fuzzing; Testing"
    assert jane["row"]["sources"] == ["ubc_dept_listing", "openalex"]
    assert [p["title"] for p in jane["papers"]] == ["P1"]
    assert "abstract" not in jane["papers"][0]
    # flagged profs still load from the listing, without OpenAlex data
    assert other["row"]["openalex_id"] is None and other["papers"] == []
    assert other["row"]["sources"] == ["ubc_dept_listing"]


def test_qmd_export_uses_db_ids_when_given():
    records = build(LISTING, MATCHES)
    assert qmd_export(records)[0]["researcher_id"] == "jane-doe"
    out = qmd_export(records, {"jane-doe": 7, "no-match": 8})
    assert [r["researcher_id"] for r in out] == ["7", "8"]
    assert out[0]["papers"] == [{"title": "P1", "year": 2024, "doi": None}]
    assert out[0]["research_groups"] == ["Systems"]
    # the prof page and drafts need these
    assert out[0]["email"] == "jdoe@cs.ubc.ca"
    assert out[0]["profile_url"] == "https://www.cs.ubc.ca/people/jane-doe"


class FakePostgrest:
    """Tiny in-memory stand-in for the tables apply() touches."""

    KEYS = {"researchers": "researcher_id", "papers": "id", "labs": "lab_id"}

    def __init__(self):
        names = [*self.KEYS, "researcher_papers", "researcher_labs"]
        self.tables = {t: [] for t in names}

    def __call__(self, request):
        table = request.url.path.rsplit("/", 1)[-1]
        rows = self.tables[table]
        params = dict(request.url.params)
        params.pop("select", None)
        if request.method == "GET":
            ((col, cond),) = params.items()
            values = {v.strip('"') for v in cond[4:-1].split(",")}
            return httpx.Response(200, json=[r for r in rows if str(r[col]) in values])
        if request.method == "POST":
            new = json.loads(request.content)
            for row in new:
                if key := self.KEYS.get(table):
                    row[key] = len(rows) + 1
                rows.append(row)
            return httpx.Response(201, json=new)
        if request.method == "PATCH":
            ((col, cond),) = params.items()
            for r in rows:
                if str(r[col]) == cond[3:]:
                    r.update(json.loads(request.content))
            return httpx.Response(204)
        raise AssertionError(request.method)


def test_apply_inserts_then_reruns_without_duplicates():
    fake = FakePostgrest()
    db = Supabase("https://x.supabase.co", "key", transport=httpx.MockTransport(fake))
    records = build(LISTING, MATCHES)

    ids = apply(db, records)
    assert ids == {"jane-doe": 1, "no-match": 2}

    records[0]["row"]["title"] = "Associate Professor"
    assert apply(db, records) == ids
    assert len(fake.tables["researchers"]) == 2
    assert fake.tables["researchers"][0]["title"] == "Associate Professor"
    assert len(fake.tables["papers"]) == 1
    assert fake.tables["researcher_papers"] == [{"researcher_id": 1, "paper_id": 1}]
    assert fake.tables["researcher_labs"] == [{"researcher_id": 1, "lab_id": 1}]
