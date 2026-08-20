import json
import faiss
import numpy as np


# Load the embeddings we already created
with open("knowledge/index.json", "r") as file:
    records = json.load(file)


# Pull only the embeddings out
embeddings = [
    record["embedding"]
    for record in records
]


# Convert Python lists into a NumPy array
vectors = np.array(
    embeddings,
    dtype="float32"
)


# Normalize every vector
faiss.normalize_L2(vectors)


# Determine embedding size
dimensions = vectors.shape[1]


# Create an exact inner-product index
index = faiss.IndexFlatIP(dimensions)


# Add our vectors to FAISS
index.add(vectors)


# Save the FAISS index to disk
faiss.write_index(
    index,
    "knowledge/vectors.faiss"
)


print(f"Created FAISS index with {index.ntotal} vectors.")
print(f"Each vector has {dimensions} dimensions.")