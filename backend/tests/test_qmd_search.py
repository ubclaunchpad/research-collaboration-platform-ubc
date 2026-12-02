import json

import pytest

from app.search import qmd_search

PROF = {
    "id": 7,
    "full_name": "Jane Doe",
    "title": "Professor",
    "department": "Computer Science",
    "research_groups": ["HCI"],
    "topics": ["Usability and User Interface Design", "Human-Computer Interaction"],
    "papers": [{"title": "Screen readers in the wild", "year": 2024}],
}


def test_markdown_has_facts_only():
    md = qmd_search.to_markdown(PROF)
    assert md.startswith("# Jane Doe\n")
    assert "- Human-Computer Interaction" in md
    assert "- Screen readers in the wild (2024)" in md


def test_export_writes_files_and_drops_removed_profs(tmp_path):
    (tmp_path / "old.md").write_text("gone")
    qmd_search.export_profiles([PROF], tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["7.md", "_meta.json"]


def test_why_prefers_topics_then_papers_then_fallback():
    meta = {"topics": PROF["topics"], "papers": ["Screen readers in the wild"]}
    assert "human-computer interaction" in qmd_search.why(
        {"interests": ["human-computer interaction"]}, meta
    )
    assert "screen readers" in qmd_search.why({"interests": ["screen readers"]}, meta)
    assert qmd_search.why({"interests": ["robotics"]}, meta).startswith("Works on")
    no_topics = {"topics": [], "papers": []}
    assert qmd_search.why({"interests": ["robotics"]}, no_topics).startswith("Research")


def test_query_has_one_lex_line_per_term_and_strips_syntax():
    q = qmd_search.build_query(
        {"interests": ["NLP", '-"robots"'], "skills": ["Python"]}
    )
    assert q.splitlines() == [
        "lex: NLP",
        "lex: robots",
        "lex: Python",
        "vec: research on NLP, robots, Python",
    ]


def test_missing_qmd_gives_a_clear_error(tmp_path, monkeypatch):
    monkeypatch.setattr(qmd_search, "QMD_BIN", tmp_path / "qmd")
    with pytest.raises(RuntimeError, match="npm ci"):
        qmd_search._qmd("status")


def test_empty_profile_is_rejected():
    with pytest.raises(ValueError):
        qmd_search.build_query({"interests": [" "], "skills": []})


def test_search_maps_ids_and_drops_weak_hits(tmp_path, monkeypatch):
    qmd_search.export_profiles([PROF, {**PROF, "id": 8}], tmp_path)
    monkeypatch.setattr(qmd_search, "PROFS_DIR", tmp_path)
    hits = [
        {"file": "qmd://profs/7.md?index=x", "score": 1,
         "explain": {"ftsScores": [], "vectorScores": [0.45]}},
        {"file": "qmd://profs/8.md?index=x", "score": 0.5,
         "explain": {"ftsScores": [], "vectorScores": [0.12]}},
    ]  # fmt: skip
    monkeypatch.setattr(qmd_search, "_qmd", lambda *a: json.dumps(hits))
    results = qmd_search.search({"interests": ["human-computer interaction"]})
    assert [r["researcher_id"] for r in results] == ["7"]
    assert results[0]["why"].startswith("Shares your interest")
