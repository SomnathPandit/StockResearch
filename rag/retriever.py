
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
import configs

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small"
)

vector_store = Chroma(
    collection_name="management_research",
    embedding_function=embeddings,
    persist_directory=configs.VECTOR_DB_DIR
)


def retrieve_company_evidence(
    ticker: str,
    query: str,
    k: int = 5
):
    results = vector_store.similarity_search(
        query=query,
        k=k,
        filter={"ticker": ticker.upper()}
    )

    evidence = []

    for doc in results:
        evidence.append({
            "text": doc.page_content,
            "source": doc.metadata.get("filename"),
            "page": doc.metadata.get("page"),
            "document_type": doc.metadata.get("document_type"),
            "fiscal_year": doc.metadata.get("fiscal_year"),
            "source_url": doc.metadata.get("source_url")
        })

    return evidence
