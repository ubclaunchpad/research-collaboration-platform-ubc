import httpx
import pytest

from app import drafts
from tests.test_endpoints import PROFILE, auth

PROF = {
    "full_name": "Jane Doe",
    "title": "Associate Professor, Computer Science",
    "email": "jdoe@cs.ubc.ca",
    "topics": ["Accessibility", "Human-Computer Interaction"],
    "papers": [
        {"title": "Old paper", "year": 2010},
        {"title": "New paper", "year": 2024},
    ],
}


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    # backend/.env may hold a real key, tests must never call OpenRouter
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)


class FakeResponse:
    def __init__(self, content, status=200):
        self.content, self.status = content, status

    def raise_for_status(self):
        if self.status >= 400:
            raise httpx.HTTPStatusError("x", request=None, response=None)

    def json(self):
        return {"choices": [{"message": {"content": self.content}}]}


def test_template_without_key_uses_only_known_facts():
    d = drafts.generate(PROFILE, PROF)
    assert d["to"] == "jdoe@cs.ubc.ca"
    assert d["subject"] == "Undergraduate research inquiry: accessibility"
    assert d["body"].startswith("Dear Professor Doe,")
    assert "Jordan Lee, a year 3 Computer Science student" in d["body"]
    assert '"New paper"' in d["body"]  # most recent paper, not the oldest
    assert "Undergraduate Research Award" in d["body"]


def test_template_handles_an_empty_profile_and_prof():
    d = drafts.generate({}, {"full_name": "Sam Lee"})
    assert d["to"] is None
    assert d["body"].startswith("Dear Sam Lee,")
    assert "[your name]" in d["body"]


def test_llm_draft_is_used_when_the_call_works(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    sent = {}

    def post(url, headers, json, timeout):
        sent.update(json)
        return FakeResponse(
            "Subject: Your accessibility work\n\nDear Professor Doe,\nHi"
        )

    d = drafts.generate(PROFILE, PROF, post=post)
    assert d == {
        "to": "jdoe@cs.ubc.ca",
        "subject": "Your accessibility work",
        "body": "Dear Professor Doe,\nHi",
    }
    prompt = sent["messages"][1]["content"]
    assert '"New paper"' in prompt and "Jordan Lee" in prompt
    assert "jdoe@cs.ubc.ca" not in prompt  # the LLM never needs the email


def _timeout(*args, **kwargs):
    raise httpx.ConnectTimeout("slow")


@pytest.mark.parametrize(
    "post",
    [
        lambda *a, **k: FakeResponse("", status=429),
        lambda *a, **k: FakeResponse("no subject line here"),
        lambda *a, **k: FakeResponse(None),
        _timeout,
    ],
)
def test_falls_back_to_template_on_any_llm_problem(monkeypatch, post):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    assert drafts.generate(PROFILE, PROF, post=post) == drafts.generate(PROFILE, PROF)


def test_drafts_endpoint(client, make_token):
    assert client.post("/drafts", json={"researcher_id": "1"}).status_code == 401
    r = client.post("/drafts", json={"researcher_id": "nope"}, headers=auth(make_token))
    assert r.status_code == 404
    client.put("/me/profile", json=PROFILE, headers=auth(make_token))
    r = client.post("/drafts", json={"researcher_id": "1"}, headers=auth(make_token))
    assert r.status_code == 200
    assert set(r.json()) == {"to", "subject", "body"}
    assert "Jordan Lee" in r.json()["body"]
