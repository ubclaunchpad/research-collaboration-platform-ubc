import pytest

from app.db import profiles
from app.search import qmd_search

PROFILE = {
    "full_name": "Jordan Lee",
    "program": "Computer Science",
    "year": 3,
    "interests": ["accessibility"],
    "skills": ["Python"],
    "looking_for": ["URA"],
}


@pytest.fixture(autouse=True)
def empty_profiles():
    profiles._profiles.clear()


def auth(make_token, sub="user-123"):
    return {"Authorization": f"Bearer {make_token(sub=sub)}"}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/me/profile"),
        ("put", "/me/profile"),
        ("post", "/search"),
        ("get", "/researchers/1"),
    ],
)
def test_endpoints_need_login(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_profile_starts_empty_then_saves(client, make_token):
    assert client.get("/me/profile", headers=auth(make_token)).json()["interests"] == []
    r = client.put("/me/profile", json=PROFILE, headers=auth(make_token))
    assert r.status_code == 200
    assert client.get("/me/profile", headers=auth(make_token)).json() == PROFILE


def test_students_only_see_their_own_profile(client, make_token):
    client.put("/me/profile", json=PROFILE, headers=auth(make_token, "alice"))
    other = client.get("/me/profile", headers=auth(make_token, "bob")).json()
    assert other["full_name"] is None


def test_profile_rejects_bad_values(client, make_token):
    bad = {**PROFILE, "looking_for": ["job"]}
    assert (
        client.put("/me/profile", json=bad, headers=auth(make_token)).status_code == 422
    )


def test_search_needs_a_profile_first(client, make_token):
    assert client.post("/search", headers=auth(make_token)).status_code == 400


def test_search_returns_matches_with_prof_details(client, make_token, monkeypatch):
    monkeypatch.setattr(
        qmd_search,
        "search",
        lambda profile, limit: [
            {"researcher_id": "4", "score": 1.0, "why": "Shares your interest."},
            {"researcher_id": "999", "score": 0.5, "why": "gone"},
        ],
    )
    client.put("/me/profile", json=PROFILE, headers=auth(make_token))
    matches = client.post("/search", headers=auth(make_token)).json()
    assert [m["researcher_id"] for m in matches] == ["4"]  # unknown id dropped
    assert matches[0]["full_name"] == "Joanna McGrenere"


def test_search_down_gives_503(client, make_token, monkeypatch):
    def broken(profile, limit):
        raise RuntimeError("qmd is not installed")

    monkeypatch.setattr(qmd_search, "search", broken)
    client.put("/me/profile", json=PROFILE, headers=auth(make_token))
    assert client.post("/search", headers=auth(make_token)).status_code == 503


def test_researcher_detail_has_facts_only(client, make_token):
    r = client.get("/researchers/1", headers=auth(make_token))
    assert r.status_code == 200
    prof = r.json()
    assert prof["full_name"] == "Kevin Leyton-Brown"
    assert "bio" not in prof
    years = [p["year"] for p in prof["recent_papers"]]
    assert years == sorted(years, reverse=True)


def test_unknown_researcher_is_404(client, make_token):
    assert client.get("/researchers/999", headers=auth(make_token)).status_code == 404
