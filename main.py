import ollama

question = input("Ask me something: ")

response = ollama.chat(
    model="qwen3:4b",
    messages=[
        {
            "role": "user",
            "content": question
        }
    ]
)

print("\nAI Response:\n")
print(response["message"]["content"])