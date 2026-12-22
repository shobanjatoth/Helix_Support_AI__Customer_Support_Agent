
# import hashlib
# from pathlib import Path

# from pypdf import PdfReader
# from langchain_text_splitters import RecursiveCharacterTextSplitter

# from app.services.pinecone_service import (
#     get_policy_index,
#     POLICY_NAMESPACE,
# )


# DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# CHUNK_SIZE = 800
# CHUNK_OVERLAP = 120


# def create_chunk_id(
#     filename: str,
#     page_number: int,
#     chunk_index: int,
#     text: str,
# ) -> str:
#     """Generate a stable ID so re-ingestion replaces existing chunks."""
#     content = f"{filename}:{page_number}:{chunk_index}:{text}"
#     return hashlib.sha256(content.encode("utf-8")).hexdigest()


# def ingest_policy_pdfs() -> dict:
#     """Extract, chunk, and upload policy PDFs to Pinecone."""

#     pdf_files = sorted(DATA_DIR.glob("*.pdf"))

#     if not pdf_files:
#         raise FileNotFoundError(
#             f"No PDF files found in {DATA_DIR}"
#         )

#     splitter = RecursiveCharacterTextSplitter(
#         chunk_size=CHUNK_SIZE,
#         chunk_overlap=CHUNK_OVERLAP,
#     )

#     index = get_policy_index()
#     documents = []

#     for pdf_path in pdf_files:
#         reader = PdfReader(str(pdf_path))
#         title = pdf_path.stem.replace("_", " ")

#         for page_number, page in enumerate(reader.pages, start=1):
#             page_text = page.extract_text() or ""

#             if not page_text.strip():
#                 continue

#             chunks = splitter.split_text(page_text)

#             for chunk_index, chunk in enumerate(chunks):
#                 document_id = create_chunk_id(
#                     pdf_path.name,
#                     page_number,
#                     chunk_index,
#                     chunk,
#                 )

#                 documents.append(
#                     {
#                         "_id": document_id,
#                         "chunk_text": chunk,
#                         "title": title,
#                         "source": pdf_path.name,
#                         "page": page_number,
#                         "chunk_index": chunk_index,
#                         "document_type": "policy",
#                     }
#                 )

#     if not documents:
#         raise ValueError(
#             "No readable text was extracted from the PDF files."
#         )

#     # Pinecone generates embeddings for chunk_text automatically.
#     result = index.documents.batch_upsert(
#         namespace=POLICY_NAMESPACE,
#         documents=documents,
#     )

#     errors = getattr(result, "errors", [])

#     if errors:
#         for error in errors:
#             print(
#                 f"Upload error - batch {error.batch_index}: "
#                 f"{error.error_message}"
#             )

#         raise RuntimeError(
#             f"Pinecone ingestion encountered {len(errors)} batch errors."
#         )

#     return {
#         "pdf_files": len(pdf_files),
#         "chunks_created": len(documents),
#         "namespace": POLICY_NAMESPACE,
#     }


# if __name__ == "__main__":
#     summary = ingest_policy_pdfs()

#     print("\nPDF ingestion completed successfully.")
#     print("PDF files:", summary["pdf_files"])
#     print("Chunks uploaded:", summary["chunks_created"])
#     print("Namespace:", summary["namespace"])



















import hashlib
from pathlib import Path

from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.services.pinecone_service import (
    get_policy_index,
    POLICY_NAMESPACE,
)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

CHUNK_SIZE = 800
CHUNK_OVERLAP = 120


def create_chunk_id(
    filename: str,
    page_number: int,
    chunk_index: int,
    text: str,
) -> str:
    """Generate a deterministic ID for each PDF chunk."""
    content = f"{filename}:{page_number}:{chunk_index}:{text}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def ingest_policy_pdfs() -> dict:
    """Replace policy namespace contents with the current PDF data."""

    pdf_files = sorted(DATA_DIR.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in {DATA_DIR}"
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )

    index = get_policy_index()

    # Remove old chunks to prevent stale records after content changes.
    index.documents.delete(
    namespace=POLICY_NAMESPACE,
    delete_all=True,
)
    documents = []

    for pdf_path in pdf_files:
        reader = PdfReader(str(pdf_path))
        title = pdf_path.stem.replace("_", " ")

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""

            if not page_text.strip():
                continue

            chunks = splitter.split_text(page_text)

            for chunk_index, chunk in enumerate(chunks):
                document_id = create_chunk_id(
                    pdf_path.name,
                    page_number,
                    chunk_index,
                    chunk,
                )

                documents.append({
                    "_id": document_id,
                    "chunk_text": chunk,
                    "title": title,
                    "source": pdf_path.name,
                    "page": page_number,
                    "chunk_index": chunk_index,
                    "document_type": "policy",
                })

    if not documents:
        raise ValueError(
            "No readable text was extracted from the PDF files."
        )

    result = index.documents.batch_upsert(
        namespace=POLICY_NAMESPACE,
        documents=documents,
    )

    errors = getattr(result, "errors", [])

    if errors:
        for error in errors:
            print(
                f"Upload error - batch {error.batch_index}: "
                f"{error.error_message}"
            )

        raise RuntimeError(
            f"Pinecone ingestion encountered {len(errors)} batch errors."
        )

    return {
        "pdf_files": len(pdf_files),
        "chunks_uploaded": len(documents),
        "namespace": POLICY_NAMESPACE,
    }


if __name__ == "__main__":
    summary = ingest_policy_pdfs()

    print("\nPDF ingestion completed successfully.")
    print("PDF files:", summary["pdf_files"])
    print("Chunks uploaded:", summary["chunks_uploaded"])
    print("Namespace:", summary["namespace"])

