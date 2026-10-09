import json
import chromadb
from sentence_transformers import SentenceTransformer

# Step 1: Load evidence data
with open("data/evidence/evidence.json", "r", encoding="utf-8-sig") as f:
    evidence_data = json.load(f)

print(f"Loaded {len(evidence_data)} evidence documents")

# Step 2: Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Step 3: Create a persistent ChromaDB client
# 'persistent' means data is saved to disk, not just kept in memory
client = chromadb.PersistentClient(path="data/evidence/chroma_db")

# Step 4: Create (or get) a collection - like a "table" for our vectors
collection = client.get_or_create_collection(name="evidence_collection")

# Step 5: Prepare data for insertion
documents = []       # the actual text content (what gets embedded)
metadatas = []        # title, source, date, url, category
ids = []              # unique IDs

for item in evidence_data:
    documents.append(item["content"])
    metadatas.append({
        "title": item["title"],
        "source": item["source"],
        "date": item["date"],
        "url": item["url"],
        "category": item["category"]
    })
    ids.append(item["id"])

# Step 6: Generate embeddings for all documents at once
embeddings = model.encode(documents).tolist()

# Step 7: Add everything to the ChromaDB collection
collection.add(
    documents=documents,
    embeddings=embeddings,
    metadatas=metadatas,
    ids=ids
)

print(f"Added {len(documents)} documents to ChromaDB collection.")
print("Collection count:", collection.count())

