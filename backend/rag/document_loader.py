
import pymupdf
from pathlib import Path

def load_pdf(file_path):
    document = pymupdf.open(file_path)

    pages = []

    for page_number, page in enumerate(document, start=1):
        text = page.get_text()

        pages.append({
            "text": text,
            "page": page_number,
            "source": Path(file_path).name
        })

    document.close()

    return pages

def load_all_documents():
    project_root = Path(__file__).resolve().parents[1]

    documents_folder = (
        project_root / "documents" / "punjab" / "phagwara"
    )

    all_pages = []

    for pdf_file in documents_folder.rglob("*.pdf"):
        print(f"Loading: {pdf_file.name}")

        pages = load_pdf(pdf_file)

        all_pages.extend(pages)

    return all_pages
if __name__ == "__main__":
    documents = load_all_documents()

    print("\nTotal pages extracted:", len(documents))

    for item in documents:
        print(
            f"Source: {item['source']} | "
            f"Page: {item['page']} | "
            f"Characters: {len(item['text'])}"
        )