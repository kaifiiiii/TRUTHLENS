from rag.retriever import retrieve_evidence
from rag.live_search import live_search


def get_combined_evidence(claim: str, top_k_curated: int = 3, top_k_live: int = 3):
    """
    Combines curated (ChromaDB) evidence with live web search evidence
    for a single claim.

    Returns a dict:
        - evidence: combined list of evidence dicts (curated first, then live)
        - has_relevant_evidence: bool (True if either source found something)
        - curated_count: int
        - live_count: int
    """
    curated_result = retrieve_evidence(claim, top_k=top_k_curated)
    live_result = live_search(claim, max_results=top_k_live)

    curated_evidence = curated_result["evidence"]
    live_evidence = live_result["results"] if live_result["success"] else []

    combined = curated_evidence + live_evidence

    has_relevant_evidence = curated_result["has_relevant_evidence"] or len(live_evidence) > 0

    return {
        "evidence": combined,
        "has_relevant_evidence": has_relevant_evidence,
        "curated_count": len(curated_evidence),
        "live_count": len(live_evidence)
    }


if __name__ == "__main__":
    test_claim = "Does 5G technology spread the coronavirus?"
    result = get_combined_evidence(test_claim)

    print("Has relevant evidence:", result["has_relevant_evidence"])
    print("Curated sources:", result["curated_count"], "| Live sources:", result["live_count"])
    print()

    for ev in result["evidence"]:
        print(f"[{ev['source_type']}]", ev["title"], "-", ev["source"])