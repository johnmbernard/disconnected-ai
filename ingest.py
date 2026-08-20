import ollama
import json

# Load our knowledge
with open("knowledge/test.txt", "r") as file:
    knowledge = file.read()

# Break knowledge into chunks
chunks = knowledge.split("\n\n")

records = []

# Create an embedding for each chunk
for chunk in chunks:
    response = ollama.embed(
        model="nomic-embed-text",
        input=chunk
    )

    embedding = response["embeddings"][0]

    record = {
        "text": chunk,
        "embedding": embedding
    }

    records.append(record)

# Save everything to disk
with open("knowledge/index.json", "w") as file:
    json.dump(records, file)

print(f"Successfully indexed {len(records)} chunks.")