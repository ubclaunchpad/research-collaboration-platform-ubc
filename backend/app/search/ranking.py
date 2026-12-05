from .bm25 import bm25, tokenize


def explain_match(professor: dict, contributions: dict[str, float]) -> str:
    if not contributions:
        return "There's limited evidence of a specific shared topic."

    keyword = ""
    highest_score = 0.0

    for word, score in contributions.items():
        if score > highest_score:
            keyword = word
            highest_score = score

    for group in professor.get("research_groups", []):
        if keyword in tokenize(group):
            break
    else:
        return "There's limited evidence of a specific shared topic."

    explanation = f"Your keyword “{keyword}” matched their research group “{group}”"
    for paper in professor.get("papers", []):
        title = paper.get("title") or ""
        if keyword in tokenize(title):
            return f"{explanation}, and their paper “{title}” also mentions it."

    return f"{explanation}."


def rank_professors_bm25(student: dict, researchers: list[dict]) -> list[dict]:
    query = sorted(set(tokenize(" ".join(student["interest"]))))
    documents = [" ".join(row.get("research_groups", [])) for row in researchers]

    has_text = False
    for document in documents:
        if tokenize(document):
            has_text = True
            break
    if not query or not has_text:
        return []

    index = bm25(documents)
    results = []

    for i in range(len(researchers)):
        researcher = researchers[i]
        document = documents[i]
        score = 0.0
        contributions = {}
        for word in query:
            contribution = index.score(document, word)
            score += contribution
            if contribution > 0:
                contributions[word] = contribution

        results.append(
            {
                "professor": researcher,
                "score": score,
                "explanation": explain_match(researcher, contributions),
            }
        )

    return sorted(results, key=lambda result: result["score"], reverse=True)
