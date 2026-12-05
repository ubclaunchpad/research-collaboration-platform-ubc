from .bm25 import bm25

def rank_professors_bm25(student:dict, researchers:list[dict])->list[dict]:
    query = set(" ".join(student["interest"]).lower().split())
    documents = [" ".join(row.get("research_groups", [])) for row in researchers]
    
    has_text = False
    for document in documents:
        if document.strip() != "":
            has_text = True
            break
    if not query or not has_text:
        return []
    
    index = bm25(documents)    
    results = []
    
    for i in range(len(researchers)):
        researcher = researchers[i]
        document = documents[i]
        score = 0
        for word in query:
            score += index.score(document, word)
        results.append({"professor": researcher, "score": score})
        
    return sorted(results, key=lambda result: result["score"], reverse=True)