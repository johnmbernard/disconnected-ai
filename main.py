import ollama
import json
import faiss
import numpy as np


# -----------------------------
# LOAD METADATA
# -----------------------------

with open("knowledge/index.json", "r") as file:
    records = json.load(file)


# -----------------------------
# LOAD FAISS INDEX
# -----------------------------

index = faiss.read_index(
    "knowledge/vectors.faiss"
)


# -----------------------------
# ASK USER A QUESTION
# -----------------------------

question = input("Ask a question about Project Raven: ")


# -----------------------------
# EMBED QUESTION
# -----------------------------

response = ollama.embed(
    model="nomic-embed-text",
    input=question
)

question_embedding = response["embeddings"][0]


# -----------------------------
# PREPARE QUESTION FOR FAISS
# -----------------------------

query_vector = np.array(
    [question_embedding],
    dtype="float32"
)

faiss.normalize_L2(query_vector)


# -----------------------------
# SEARCH FAISS
# -----------------------------

scores, ids = index.search(
    query_vector,
    3
)

retrieved_chunks = []

for score, record_id in zip(scores[0], ids[0]):
    retrieved_chunks.append(
        {
            "score": score,
            "text": records[record_id]["text"]
        }
    )

# -----------------------------
# BUILD PROMPT
# -----------------------------

knowledge_text = "\n\n".join(
    chunk["text"]
    for chunk in retrieved_chunks
)

prompt = f"""
Use ONLY the information provided in KNOWLEDGE to answer the question.

If the answer cannot be found in KNOWLEDGE, say:
"I don't know based on the provided knowledge."

KNOWLEDGE:
{knowledge_text}

QUESTION:
{question}
"""

# -----------------------------
# ASK QWEN
# -----------------------------

response = ollama.chat(
    model="qwen3:4b",
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)


# -----------------------------
# DISPLAY RESULTS
# -----------------------------

print("\nRetrieved Knowledge:\n")

for i, chunk in enumerate(retrieved_chunks, start=1):
    print(f"Result {i}")
    print(f"Similarity Score: {chunk['score']}")
    print(chunk["text"])
    print()

print("\nAI Response:\n")
print(response["message"]["content"])