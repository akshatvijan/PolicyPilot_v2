
from functools import lru_cache

from langchain_core.embeddings import Embeddings
from langchain_milvus import Milvus

from policy_pilot.ingestion.embedder import (
    embed_query as generate_query_embedding
)

from policy_pilot.vector_store.milvus_store import (
    COLLECTION_NAME,
    MILVUS_PATH
)


class QueryEmbeddings(Embeddings):
    """Reuse the existing Sentence Transformer query embedding."""

    def embed_query(self, text: str) -> list[float]:
        """Generate embedding for an employee question."""

        return generate_query_embedding(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Prevent accidental regeneration of document embeddings."""

        raise NotImplementedError(
            "Document embeddings are already stored in Milvus."
        )


@lru_cache(maxsize=1)
def get_vector_store() -> Milvus:
    """Connect LangChain to the existing Milvus collection."""

    vector_store = Milvus(
        embedding_function=QueryEmbeddings(),

        collection_name=COLLECTION_NAME,

        connection_args={
            "uri": str(MILVUS_PATH)
        },

        primary_field="chunk_id",
        text_field="text",
        vector_field="embedding",

        auto_id=False,
        enable_dynamic_field=False,
        drop_old=False,

        search_params={
            "metric_type": "COSINE",
            "params": {}
        }
    )

    # Load existing collection into memory
    vector_store.client.load_collection(
        collection_name=COLLECTION_NAME
    )

    return vector_store


def create_policy_retriever(
    country: str,
    role: str = "employee",
    top_k: int = 3
):
    """Create a country- and role-aware policy retriever."""

    # Validate country
    if not country or not country.strip():
        raise ValueError("Employee country is required.")

    country = country.strip().upper()

    # Validate role
    role = role.strip().lower()

    if role not in ("employee", "manager"):
        raise ValueError(
            "Role must be either employee or manager."
        )

    # Validate top_k
    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    # Escape country value for Milvus filter
    safe_country = (
        country.replace("\\", "\\\\")
        .replace('"', '\\"')
    )

    # Include global and country-specific policies
    country_filter = (
        f'country in ["GLOBAL", "{safe_country}"]'
    )

    # Apply role-based access filtering
    if role == "manager":
        audience_filter = (
            'audience in ["all_employees", "managers_only"]'
        )
    else:
        audience_filter = (
            'audience == "all_employees"'
        )

    # Combine metadata filters
    filter_expression = (
        f'({country_filter}) and '
        f'({audience_filter}) and '
        'status == "active"'
    )

    # Get existing vector store
    vector_store = get_vector_store()

    # Create LangChain retriever
    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": top_k,
            "expr": filter_expression
        }
    )

    return retriever
