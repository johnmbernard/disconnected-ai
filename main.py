import ollama
import math
import json


def cosine_similarity(vector_a, vector_b):
    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a * a for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b * b for b in vector_b)
    )

    return dot_product / (magnitude_a * magnitude_b)


# -----------------------------
# LOAD SAVED INDEX
# -----------------------------

with open("knowledge/index.json", "r") as file:
    records = json.load(file)


# -----------------------------
# ASK USER A QUESTION
# -----------------------------

question = input("Ask a question about Project Raven: ")


# -----------------------------
# EMBED ONLY THE QUESTION
# -----------------------------

response = ollama.embed(
    model="nomic-embed-text",
    input=question
)

question_embedding = response["embeddings"][0]


# -----------------------------
# SEARCH SAVED EMBEDDINGS
# -----------------------------

best_chunk = ""
best_score = -1

for record in records:
    chunk = record["text"]
    chunk_embedding = record["embedding"]

    score = cosine_similarity(
        question_embedding,
        chunk_embedding
    )

    if score > best_score:
        best_score = score
        best_chunk = chunk


# -----------------------------
# BUILD PROMPT
# -----------------------------

prompt = f"""
Use ONLY the information provided in KNOWLEDGE to answer the question.

If the answer cannot be found in KNOWLEDGE, say:
"I don't know based on the provided knowledge."

KNOWLEDGE:
{best_chunk}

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
print(best_chunk)

print("\nSimilarity Score:")
print(best_score)

print("\nAI Response:\n")
print(response["message"]["content"])