from langchain_ollama import OllamaEmbeddings

embeddings = OllamaEmbeddings(
    model="embeddinggemma",
    base_url="http://127.0.0.1:11434"
)


def embed_documents(texts: list[str]) -> list[list[float]]:
    return embeddings.embed_documents(texts)


def embed_query(question: str) -> list[float]:
    return embeddings.embed_query(question)
