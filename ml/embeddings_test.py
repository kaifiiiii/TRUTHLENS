from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load the pretrained sentence embedding model
# This downloads the model the first time (cached locally afterward)
model = SentenceTransformer("all-MiniLM-L6-v2")

# A claim and two candidate evidence sentences: one relevant, one not
claim = "Does 5G cause the spread of coronavirus?"
evidence_relevant = "Viruses cannot travel on radio waves or mobile networks."
evidence_irrelevant = "Mount Everest is the highest mountain above sea level."

# Convert all three texts into embedding vectors
embeddings = model.encode([claim, evidence_relevant, evidence_irrelevant])

print("Embedding shape (per sentence):", embeddings[0].shape)
print()

# Compute cosine similarity between the claim and each evidence sentence
sim_relevant = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
sim_irrelevant = cosine_similarity([embeddings[0]], [embeddings[2]])[0][0]

print("Similarity (claim vs relevant evidence):", sim_relevant)
print("Similarity (claim vs irrelevant evidence):", sim_irrelevant)
