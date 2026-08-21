def chunk_text(text, max_words=200):
    paragraphs = text.split("\n\n")

    chunks = []
    current_chunk = []
    current_word_count = 0

    for paragraph in paragraphs:
        paragraph = paragraph.strip()

        if not paragraph:
            continue

        paragraph_word_count = len(paragraph.split())

        if current_word_count + paragraph_word_count > max_words:
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))

            current_chunk = [paragraph]
            current_word_count = paragraph_word_count

        else:
            current_chunk.append(paragraph)
            current_word_count += paragraph_word_count

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks


# temporary

# -----------------------------
# LOAD REAL DOCUMENT
# -----------------------------

with open("documents/federalist_papers.txt", "r") as file:
    document = file.read()


# -----------------------------
# EXTRACT FEDERALIST NO. 1
# -----------------------------

start_marker = "FEDERALIST No. 1"
end_marker = "FEDERALIST No. 2"

start_index = document.find(start_marker)
end_index = document.find(end_marker)

federalist_1 = document[start_index:end_index]


# -----------------------------
# CHUNK FEDERALIST NO. 1
# -----------------------------

chunks = chunk_text(
    federalist_1,
    max_words=200
)


# -----------------------------
# DISPLAY RESULTS
# -----------------------------

print(f"Total chunks: {len(chunks)}")

for i, chunk in enumerate(chunks, start=1):

    print(f"\n{'=' * 60}")
    print(f"CHUNK {i}")
    print(f"Words: {len(chunk.split())}")
    print(f"{'=' * 60}\n")

    print(chunk)