
def split_text(text, chunk_size=500, overlap=50):

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks

def split_documents(documents, chunk_size=500, overlap=50):

    all_chunks = []

    for document in documents:

        source = document["source"]

        # Identify the geographical applicability of each document
        if source == "citizen_charter_phagwara.pdf":
            city = "Phagwara"
            state = "Punjab"
            scope = "city"

        elif source == "Municipal_corporation-House.pdf":
            city = "Phagwara"
            state = "Punjab"
            scope = "city"

        elif source == "SAS Nagar Police Mohali.pdf":
            city = "SAS Nagar"
            state = "Punjab"
            scope = "city"

        elif source in [
            "Grievance-Redressal-Policy.pdf",
            "PGRS-Fill-Form-v4.0-1.pdf"
        ]:
            city = None
            state = "Punjab"
            scope = "state"

        else:
            city = None
            state = None
            scope = "unknown"

        words = document["text"].split()

        start = 0
        chunk_number = 1

        while start < len(words):

            end = start + chunk_size

            chunk_text = " ".join(words[start:end])

            all_chunks.append({
                "text": chunk_text,
                "source": source,
                "page": document["page"],
                "chunk": chunk_number,
                "city": city,
                "state": state,
                "scope": scope
            })

            chunk_number += 1
            start += chunk_size - overlap

    return all_chunks




if __name__ == "__main__":

    from document_loader import load_all_documents

    # Test 1: Basic text splitting
    sample_text = " ".join(
        [f"word{i}" for i in range(1, 1201)]
    )

    sample_chunks = split_text(sample_text)

    print("BASIC TEXT SPLITTING")
    print("Total chunks:", len(sample_chunks))

    for i, chunk in enumerate(sample_chunks, start=1):
        print(f"Chunk {i}: {len(chunk.split())} words")

    # Test 2: Actual PDF documents and metadata
    documents = load_all_documents()

    chunks = split_documents(documents)

    print("\nPDF DOCUMENT SPLITTING")
    print("Total pages:", len(documents))
    print("Total chunks:", len(chunks))

    print("\nGEOGRAPHICAL METADATA")

    for chunk in chunks:
        print(
            f"Source: {chunk['source']} | "
            f"Page: {chunk['page']} | "
            f"City: {chunk['city']} | "
            f"State: {chunk['state']} | "
            f"Scope: {chunk['scope']}"
        )

