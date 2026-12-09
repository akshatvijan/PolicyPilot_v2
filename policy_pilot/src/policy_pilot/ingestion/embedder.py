
from functools import lru_cache

from sentence_transformers import SentenceTransformer


MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load the embedding model only once."""

    return SentenceTransformer(MODEL_NAME)


def embed_chunks(chunks):
    """Generate embeddings for document chunks."""

    if not chunks:
        return []

    model = get_embedding_model()

    texts = [
        chunk.page_content
        for chunk in chunks
    ]

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    results = []

    for chunk, embedding in zip(chunks, embeddings):

        results.append({
            "chunk_id": chunk.metadata["chunk_id"],
            "text": chunk.page_content,
            "metadata": chunk.metadata,
            "embedding": embedding.tolist()
        })

    return results


def embed_query(query):
    """Generate embedding for an employee question."""

    model = get_embedding_model()

    embedding = model.encode(
        query,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embedding.tolist()
