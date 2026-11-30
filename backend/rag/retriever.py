
import chromadb
from pathlib import Path

from .embedding import generate_embeddings


# Connect to the existing ChromaDB database
database_path = Path(__file__).resolve().parent / "chroma_db"

client = chromadb.PersistentClient(
    path=str(database_path)
)

collection = client.get_collection(
    name="phagwara_government_documents"
)



def retrieve_documents(query, city=None, state="Punjab", n_results=3):

    # Retrieve documents belonging to the citizen's city
    # or documents applicable across the entire state.
    if city:
        location_filter = {
            "$or": [
                {"city": city},
                {
                    "$and": [
                        {"scope": "state"},
                        {"state": state}
                    ]
                }
            ]
        }
    else:
        # If city is unavailable, use only state-wide documents.
        location_filter = {
            "$and": [
                {"scope": "state"},
                {"state": state}
            ]
        }

    # Convert complaint into an embedding
    query_embedding = generate_embeddings([query])

    # Search only geographically relevant documents
    results = collection.query(
        query_embeddings=query_embedding.tolist(),
        n_results=n_results,
        where=location_filter
    )

    retrieved_documents = []

    if not results["documents"] or not results["documents"][0]:
        return retrieved_documents

    for i in range(len(results["documents"][0])):

        metadata = results["metadatas"][0][i]

        retrieved_documents.append({
            "text": results["documents"][0][i],
            "source": metadata["source"],
            "page": metadata["page"],
            "chunk": metadata["chunk"],
            "city": metadata["city"],
            "state": metadata["state"],
            "scope": metadata["scope"],
            "distance": results["distances"][0][i]
        })

    return retrieved_documents




if __name__ == "__main__":

    complaint = "There is no water supply in my locality."

    results = retrieve_documents(
        query=complaint,
        city="Phagwara",
        state="Punjab"
    )

    print("\nPHAGWARA LOCATION FILTER TEST")

    for i, result in enumerate(results, start=1):

        print(f"\nResult {i}")
        print("Source:", result["source"])
        print("City:", result["city"])
        print("State:", result["state"])
        print("Scope:", result["scope"])
        print("Page:", result["page"])
        print("Distance:", round(result["distance"], 4))
        print("Text:", result["text"][:250])
