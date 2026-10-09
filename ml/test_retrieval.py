import chromadb
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path="data/evidence/chroma_db")
collection = client.get_or_create_collection(name="evidence_collection")

query = "Does 5G technology spread the coronavirus?"
query_embedding = model.encode([query]).tolist()

results = collection.query(
    query_embeddings=query_embedding,
    n_results=3
)

for i in range(len(results["ids"][0])):
    print("Rank", i+1)
    print("Title:", results["metadatas"][0][i]["title"])
    print("Source:", results["metadatas"][0][i]["source"])
    print("Distance:", results["distances"][0][i])
    print()
