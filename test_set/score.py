"""Scores a search ranking against the rated pairs in pairs.csv.

python test_set/score.py                 # random ordering baseline
python test_set/score.py rankings.json   # {"S01": ["9", "6", ...], ...}
python test_set/score.py --check         # self-check of the maths
"""

import csv
import json
import math
import random
import sys
from pathlib import Path

K = 5
GOOD = 5  # only a 5 counts as a prof search must find


def load_grades(path: Path) -> dict[str, dict[str, int]]:
    grades: dict[str, dict[str, int]] = {}
    for row in csv.DictReader(path.open()):
        if row["final_rating"]:
            grades.setdefault(row["student_id"], {})[row["researcher_id"]] = int(
                row["final_rating"]
            )
    return grades


def ndcg(ranking: list[str], grades: dict[str, int], k: int = K) -> float:
    # a grade of 1 (unrelated) adds nothing, a 5 adds the most
    def dcg(ids):
        return sum(
            (2 ** (grades.get(r, 1) - 1) - 1) / math.log2(i + 2)
            for i, r in enumerate(ids[:k])
        )

    best = dcg(sorted(grades, key=grades.get, reverse=True))
    return dcg(ranking) / best if best else 0.0


def recall(ranking: list[str], grades: dict[str, int], k: int = K) -> float | None:
    good = {r for r, g in grades.items() if g >= GOOD}
    if not good:
        return None  # 0 / 0, student is skipped for recall
    return len(good & set(ranking[:k])) / len(good)


def score(rankings: dict[str, list[str]], grades: dict) -> dict[str, float]:
    ndcgs = [ndcg(rankings[s], g) for s, g in grades.items()]
    recalls = [
        r for s, g in grades.items() if (r := recall(rankings[s], g)) is not None
    ]
    return {
        "ndcg@5": sum(ndcgs) / len(ndcgs),
        "recall@5": sum(recalls) / len(recalls) if recalls else float("nan"),
    }


def random_baseline(grades: dict, runs: int = 2000, seed: int = 0) -> dict[str, float]:
    rng = random.Random(seed)
    totals = {"ndcg@5": 0.0, "recall@5": 0.0}
    for _ in range(runs):
        rankings = {s: rng.sample(list(g), len(g)) for s, g in grades.items()}
        for key, value in score(rankings, grades).items():
            totals[key] += value / runs
    return totals


def check() -> None:
    grades = {"a": 5, "b": 3, "c": 1}
    assert ndcg(["a", "b", "c"], grades) == 1.0
    assert ndcg(["c", "b", "a"], grades) < 1.0
    assert recall(["a"], grades) == 1.0 and recall(["b"], grades) == 0.0
    assert recall(["a"], {"a": 4}) is None
    print("ok")


def main(argv: list[str]) -> None:
    if argv[1:] == ["--check"]:
        return check()
    grades = load_grades(Path(__file__).with_name("pairs.csv"))
    if not grades:
        sys.exit("no final_rating values yet, rate the pairs first")
    if len(argv) > 1:
        print(score(json.loads(Path(argv[1]).read_text()), grades))
    else:
        print("random ordering:", random_baseline(grades))


if __name__ == "__main__":
    main(sys.argv)
