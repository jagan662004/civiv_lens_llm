
from sentence_transformers import SentenceTransformer

# Load a lightweight embedding model
model = SentenceTransformer(
    "all-MiniLM-L6-v2",
    device="cpu"
)


def generate_embeddings(texts):

    embeddings = model.encode(
        texts,
        batch_size=8,
        show_progress_bar=True,
        convert_to_numpy=True
    )

    return embeddings



if __name__ == "__main__":

    from document_loader import load_all_documents
    from text_splitter import split_documents

    # 1. Load actual PDF pages
    documents = load_all_documents()

    # 2. Split PDF pages into chunks
    chunks = split_documents(documents)

    # 3. Extract text from each chunk
    texts = [chunk["text"] for chunk in chunks]

    # 4. Generate embeddings
    embeddings = generate_embeddings(texts)

    # 5. Display results
    print("\nTotal PDF pages:", len(documents))
    print("Total chunks:", len(chunks))
    print("Embedding shape:", embeddings.shape)

    print("\nFirst chunk metadata:")
    print("Source:", chunks[0]["source"])
    print("Page:", chunks[0]["page"])
    print("Chunk:", chunks[0]["chunk"])

    print("\nFirst embedding:")
    print(embeddings[0])
