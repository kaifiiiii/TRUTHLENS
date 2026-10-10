import chromadb
from sentence_transformers import SentenceTransformer

# Load model and DB connection once (not per-call) - these are expensive to initialize
_model = SentenceTransformer("all-MiniLM-L6-v2")
import os
import shutil

_DB_PATH = "data/evidence/chroma_db"
if os.environ.get("VERCEL"):
    # Vercel's project folder is read-only; ChromaDB needs a writable copy in /tmp
    if not os.path.exists("/tmp/chroma_db"):
        shutil.copytree(_DB_PATH, "/tmp/chroma_db")
    _DB_PATH = "/tmp/chroma_db"

_client = chromadb.PersistentClient(path=_DB_PATH)
_collection = _client.get_or_create_collection(name="evidence_collection")

# Threshold: if the closest match's distance is above this, we treat it as
# 'no relevant evidence found'. Tuned empirically - see Phase 14 for refinement.
RELEVANCE_THRESHOLD = 1.0

def retrieve_evidence(claim: str, top_k: int = 3):
    """
    Given a claim, retrieve the top_k most relevant evidence documents.

    Returns:
        dict with:
        - 'evidence': list of evidence dicts (empty if nothing relevant found)
        - 'has_relevant_evidence': bool
    """
    query_embedding = _model.encode([claim]).tolist()

    results = _collection.query(
        query_embeddings=query_embedding,
        n_results=top_k
    )

    evidence_list = []
    num_results = len(results["ids"][0])

    for i in range(num_results):
        distance = results["distances"][0][i]
        metadata = results["metadatas"][0][i]
        content = results["documents"][0][i]

        evidence_list.append({
            "title": metadata["title"],
            "source": metadata["source"],
            "date": metadata["date"],
            "url": metadata["url"],
            "category": metadata["category"],
            "source_type": "curated",
            "content": content,
            "distance": round(float(distance), 4)
        })

    # Determine if the BEST match is actually relevant enough to use
    has_relevant_evidence = False
    if evidence_list:
        best_distance = evidence_list[0]["distance"]
        has_relevant_evidence = best_distance <= RELEVANCE_THRESHOLD

    return {
        "evidence": evidence_list if has_relevant_evidence else [],
        "has_relevant_evidence": has_relevant_evidence
    }

# Quick manual test when running this file directly
if __name__ == "__main__":
    test_claims = [
        "Does 5G technology spread the coronavirus?",
        "What is the capital of France?",
        "Did NASA find water on the moon?"
    ]
    for claim in test_claims:
        print("Claim:", claim)
        result = retrieve_evidence(claim)
        print("Has relevant evidence:", result["has_relevant_evidence"])
        for ev in result["evidence"]:
            print(" -", ev["title"], "(distance:", ev["distance"], ")")
        print()
