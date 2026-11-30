
import chromadb

# Create a persistent ChromaDB client
client = chromadb.PersistentClient(
    path="backend/rag/chroma_db"
)

# Create or access our collection
collection = client.get_or_create_collection(
    name="phagwara_government_documents"
)



def store_embeddings(chunks, embeddings):

    # Clear old records before rebuilding
    existing = collection.get()

    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    for i, chunk in enumerate(chunks):

        collection.add(
            ids=[f"chunk_{i}"],
            embeddings=[embeddings[i].tolist()],
            documents=[chunk["text"]],
            metadatas=[{
                "source": chunk["source"],
                "page": chunk["page"],
                "chunk": chunk["chunk"],
                "city": chunk["city"] or "",
                "state": chunk["state"] or "",
                "scope": chunk["scope"]
            }]
        )

    print(f"Successfully stored {len(chunks)} chunks!")


if __name__ == "__main__":

    from document_loader import load_all_documents
    from text_splitter import split_documents
    from embedding import generate_embeddings

    # 1. Load PDF documents
    documents = load_all_documents()

    # 2. Split documents into chunks
    chunks = split_documents(documents)

    # 3. Extract chunk text
    texts = [chunk["text"] for chunk in chunks]

    # 4. Generate embeddings
    embeddings = generate_embeddings(texts)

    # 5. Store everything in ChromaDB
    store_embeddings(chunks, embeddings)

    # 6. Verify storage
    print("Total records in database:", collection.count())
