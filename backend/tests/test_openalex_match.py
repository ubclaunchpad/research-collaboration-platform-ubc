import json
import urllib.error

import pytest

from app.openalex import client as client_module
from app.openalex.client import OpenAlexClient
from app.openalex.match import (
    UBC_ID,
    at_ubc,
    decide,
    fetch_profile,
    match_researcher,
    names_match,
    run,
)


def author(id_, name, institution=UBC_ID, alts=()):
    return {
        "id": id_,
        "display_name": name,
        "display_name_alternatives": list(alts),
        "orcid": None,
        "works_count": 10,
        "last_known_institutions": [{"id": institution}],
        "affiliations": [],
    }


def test_names_match_handles_accents_initials_and_surname():
    cand = author("A1", "Mathias Lecuyer")
    assert names_match("Mathias Lécuyer", cand)
    assert names_match("Mathias Lécuyer", author("A2", "M. Lécuyer"))
    assert not names_match("Mathias Lécuyer", author("A3", "Mathias Smith"))


def test_decide_matches_single_ubc_author():
    d = decide(
        "Jeff Clune", [author("A1", "Jeff Clune"), author("A2", "Jeff Clune", "I999")]
    )
    assert d.status == "matched" and d.author["id"] == "A1"


@pytest.mark.parametrize(
    "candidates,reason",
    [
        ([author("A1", "Jeff Clune", "I999")], "no same-name author at UBC"),
        (
            [author("A1", "Jeff Clune"), author("A2", "Jeff Clune")],
            "several same-name authors at UBC",
        ),
        ([], "no same-name author at UBC"),
    ],
)
def test_decide_flags_unsure_cases(candidates, reason):
    d = decide("Jeff Clune", candidates)
    assert d.status == "review" and d.reason == reason and d.author is None


def test_names_match_empty_name_is_false():
    assert not names_match("", author("A1", "Jeff Clune"))


def test_at_ubc_ignores_old_affiliations():
    old = author("A1", "Jeff Clune", "I999")
    old["affiliations"] = [{"institution": {"id": UBC_ID}, "years": [2010, 2011]}]
    assert not at_ubc(old, this_year=2026)
    old["affiliations"][0]["years"].append(2025)
    assert at_ubc(old, this_year=2026)


def work(title, coauthor="A2"):
    return {
        "id": "W" + title,
        "title": title,
        "publication_year": 2020,
        "doi": None,
        "cited_by_count": 5,
        "topics": [{"display_name": "Machine learning"}],
        "keywords": [{"display_name": "bandits"}],
        "authorships": [
            {"author": {"id": "A1", "display_name": "Jeff Clune"}},
            {"author": {"id": coauthor, "display_name": "Co Author"}},
        ],
    }


def fake_client(routes):
    def fetch(url):
        for fragment, payload in routes.items():
            if fragment in url:
                return payload
        raise AssertionError(url)

    return OpenAlexClient("me@example.com", fetch=fetch)


def test_fetch_profile_collects_papers_topics_coauthors():
    client = fake_client(
        {
            "sort=cited_by_count": {"results": [work("a"), work("b")]},
            "sort=publication_date": {"results": [work("b"), work("new")]},
        }
    )
    profile = fetch_profile(client, author("A1", "Jeff Clune"))
    # most cited first, then recent ones not already in the list
    assert [p["title"] for p in profile["papers"]] == ["a", "b", "new"]
    assert "abstract" not in profile["papers"][0]
    assert profile["topics"] == ["Machine learning"]
    assert profile["coauthors"] == [{"id": "A2", "name": "Co Author", "papers": 3}]


def test_match_researcher_flags_without_fetching_works():
    client = fake_client(
        {"/authors": {"results": [author("A1", "Jeff Clune", "I999")]}}
    )
    out = match_researcher(client, {"id": 7, "full_name": "Jeff Clune"})
    assert out["status"] == "review" and out["candidates"][0]["at_ubc"] is False
    assert out["fetched_at"]


def test_author_search_filters_to_ubc():
    seen = []
    client = OpenAlexClient(
        "me@example.com", fetch=lambda u: seen.append(u) or {"results": []}
    )
    match_researcher(client, {"id": 7, "full_name": "Jeff Clune"})
    assert "affiliations.institution.id%3AI141945490" in seen[0]


def test_common_name_with_two_ubc_authors_is_flagged():
    client = fake_client(
        {"/authors": {"results": [author("A1", "Wei Li"), author("A2", "Wei Li")]}}
    )
    out = match_researcher(client, {"id": 7, "full_name": "Wei Li"})
    assert out["status"] == "review" and len(out["candidates"]) == 2


@pytest.mark.parametrize("name", ["", "   ", None])
def test_missing_name_is_flagged_without_api_call(name):
    client = fake_client({})  # any request fails the test
    out = match_researcher(client, {"id": 7, "full_name": name})
    assert out["status"] == "review" and out["reason"] == "missing name"


def test_known_openalex_id_is_fetched_directly():
    client = fake_client(
        {
            "/authors/A1?": author("A1", "Jeff Clune"),
            "/works": {"results": []},
        }
    )
    out = match_researcher(
        client,
        {"id": 7, "full_name": "Jeff Clune", "openalex_id": "https://openalex.org/A1"},
    )
    assert out["status"] == "matched" and out["author_id"] == "A1"


def test_run_records_errors_and_saves_after_each_prof(tmp_path):
    def fetch(url):
        if "Broken" in url:
            raise RuntimeError("OpenAlex down")
        return {"results": []}

    client = OpenAlexClient("me@example.com", fetch=fetch)
    out = tmp_path / "out.json"
    profs = [
        {"id": 1, "full_name": "Broken Prof"},
        {"id": 2, "full_name": "Jeff Clune"},
    ]
    results = run(client, profs, out)
    assert [r["status"] for r in results] == ["error", "review"]
    assert "OpenAlex down" in results[0]["reason"]
    assert json.loads(out.read_text()) == results


def test_client_retries_network_errors(monkeypatch):
    calls = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return b'{"ok": true}'

    def urlopen(url, timeout):
        calls.append(url)
        if len(calls) == 1:
            raise urllib.error.URLError("connection reset")
        if len(calls) == 2:
            raise TimeoutError
        return Resp()

    monkeypatch.setattr(client_module.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(client_module.time, "sleep", lambda s: None)
    assert OpenAlexClient("me@example.com").get("authors") == {"ok": True}
    assert len(calls) == 3


def test_client_requires_contact_email():
    with pytest.raises(ValueError):
        OpenAlexClient("")


def test_client_sends_mailto():
    seen = []
    client = OpenAlexClient("me@example.com", fetch=lambda u: seen.append(u) or {})
    client.get("authors", search="x")
    assert "mailto=me%40example.com" in seen[0]
