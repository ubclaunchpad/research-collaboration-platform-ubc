import json
from pathlib import Path

import pytest

from app.search.ranking import rank_professors_bm25


def test_identical_interests_rank_first():
    partial_match = {"research_groups": ["Machine Vision"]}
    exact_match = {"research_groups": ["Machine Learning"]}
    unrelated = {"research_groups": ["Computer Graphics"]}

    results = rank_professors_bm25(
        {"interest": ["Machine Learning"]}, [unrelated, partial_match, exact_match]
    )

    assert [result["professor"] for result in results] == [
        exact_match,
        partial_match,
        unrelated,
    ]
    assert results[0]["score"] > results[1]["score"] > results[2]["score"] == 0
    assert results[2]["explanation"] == (
        "There's limited evidence of a specific shared topic."
    )


def test_explanation_uses_strongest_bm25_keyword_and_supporting_paper():
    professor = {
        "research_groups": ["AI-powered|Robotics", "Data Science"],
        "papers": [
            {"title": "Training Systems with Data"},
            {"title": "AI/ML Tools for Robotics"},
        ],
    }
    other = {"research_groups": ["Data Science"]}

    best, _ = rank_professors_bm25({"interest": ["AI_data"]}, [other, professor])

    assert best["professor"] == professor
    assert best["explanation"] == (
        "Your keyword “ai” matched their research group “AI-powered|Robotics”, "
        "and their paper “AI/ML Tools for Robotics” also mentions it."
    )


def test_explanation_skips_paper_without_whole_keyword():
    professor = {
        "research_groups": ["AI"],
        "papers": [{"title": "Training Systems with OpenAI"}],
    }

    (result,) = rank_professors_bm25({"interest": ["AI"]}, [professor])

    assert (
        result["explanation"] == "Your keyword “ai” matched their research group “AI”."
    )


@pytest.mark.parametrize(
    ("interests", "researchers"),
    [
        ([], [{"research_groups": ["Machine Learning"]}]),
        (["Machine Learning"], []),
        (["Machine Learning"], [{"research_groups": ["_/|"]}]),
    ],
)
def test_ranking_returns_no_results_without_searchable_input(interests, researchers):
    assert rank_professors_bm25({"interest": interests}, researchers) == []


def test_ranking_with_res_25_sample():
    sample = Path(__file__).resolve().parents[2] / "sample_data/researchers_sample.json"
    researchers = json.loads(sample.read_text(encoding="utf-8"))

    results = rank_professors_bm25({"interest": ["Machine Learning"]}, researchers)

    assert len(results) == len(researchers)
    scores = [result["score"] for result in results]
    assert scores == sorted(scores, reverse=True)
    assert scores[0] > 0
    assert all(result["explanation"] for result in results)
