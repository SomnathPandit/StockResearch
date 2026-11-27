from pathlib import Path
import hashlib
import configs
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma


embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small"
)

def ingest_pdf(
    pdf_path: str,
    ticker: str,
    document_type: str,
    fiscal_year: str,
    source_url: str = ""
):
    loader = PyMuPDFLoader(pdf_path)
    documents = loader.load()

    # Add document-level metadata
    document_id = hashlib.sha256(
        f"{ticker}:{Path(pdf_path).name}".encode()
    ).hexdigest()[:16]

    for doc in documents:
        doc.metadata.update({
            "ticker": ticker.upper(),
            "document_type": document_type,
            "fiscal_year": fiscal_year,
            "source_url": source_url,
            "document_id": document_id,
            "filename": Path(pdf_path).name
        })

    # Split into smaller chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True
    )
    chunks = splitter.split_documents(documents)

    # Generate deterministic chunk IDs
    ids = []

    for chunk in chunks:
        identity = (
            f"{document_id}:"
            f"{chunk.metadata.get('page', 0)}:"
            f"{chunk.metadata.get('start_index', 0)}"
        )
        ids.append(
            hashlib.sha256(identity.encode()).hexdigest()
        )

    vector_store = Chroma(
        collection_name="management_research",
        embedding_function=embeddings,
        persist_directory=configs.VECTOR_DB_DIR
    )

    vector_store.add_documents(
        documents=chunks,
        ids=ids
    )

    print(
        f"Ingested {len(chunks)} chunks "
        f"for {ticker} - {Path(pdf_path).name}"
    )


if __name__ == "__main__":
    ingest_pdf(
        pdf_path="data/bhel-annual-report-2026.pdf",
        ticker="BHEL",
        document_type="annual_report",
        fiscal_year="2025-26",
        source_url="https://www.bseindia.com/xml-data/corpfiling/AttachHis/04116f8e-fa1a-4abc-9e5f-f3c8be2db99f.pdf"
    )
