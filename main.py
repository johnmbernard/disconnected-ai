import ollama
import math


# -----------------------------
# COSINE SIMILARITY
# -----------------------------

def cosine_similarity(vector_a, vector_b):
    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    return dot_product / (magnitude_a * magnitude_b)


# -----------------------------
# LOAD KNOWLEDGE
# -----------------------------

with open("knowledge/test.txt", "r") as file:
    knowledge = file.read()

chunks = knowledge.split("\n\n")


# -----------------------------
# EMBED KNOWLEDGE
# -----------------------------

chunk_embeddings = []

for chunk in chunks:
    response = ollama.embed(
        model="nomic-embed-text",
        input=chunk
    )

    chunk_embeddings.append(response["embeddings"][0])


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
# FIND BEST CHUNK
# -----------------------------

best_chunk = ""
best_score = -1

for chunk, chunk_embedding in zip(chunks, chunk_embeddings):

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