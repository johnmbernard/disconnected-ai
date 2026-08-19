import ollama
import math

sentences = [
    "How long does the battery last?",
    "How long can the device operate without being plugged in?",
    "Napoleon invaded Russia in 1812."
]

embeddings = []

for sentence in sentences:
    response = ollama.embed(
        model="nomic-embed-text",
        input=sentence
    )

    embedding = response["embeddings"][0]
    embeddings.append(embedding)


def cosine_similarity(vector_a, vector_b):
    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    return dot_product / (magnitude_a * magnitude_b)


similarity_1 = cosine_similarity(
    embeddings[0],
    embeddings[1]
)

similarity_2 = cosine_similarity(
    embeddings[0],
    embeddings[2]
)


print("Sentence 1:")
print(sentences[0])

print("\nSentence 2:")
print(sentences[1])

print("\nSimilarity:")
print(similarity_1)


print("\n-----------------------------\n")


print("Sentence 1:")
print(sentences[0])

print("\nSentence 3:")
print(sentences[2])

print("\nSimilarity:")
print(similarity_2)