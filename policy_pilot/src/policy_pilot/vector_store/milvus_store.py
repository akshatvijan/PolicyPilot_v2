
from pathlib import Path
from functools import lru_cache

from pymilvus import MilvusClient, DataType


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[3]

# Milvus database storage
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

MILVUS_PATH = DATA_DIR / "milvus_policies.db"

# Collection configuration
COLLECTION_NAME = "hr_policies"
EMBEDDING_DIMENSION = 384


@lru_cache(maxsize=1)
def get_milvus_client():
    """
    Create and reuse a single Milvus Lite client.

    Avoid creating unnecessary gRPC connections
    for every database operation.
    """

    print("Initializing Milvus Lite client...")

    return MilvusClient(uri=str(MILVUS_PATH))


def create_collection():
    """Create Milvus collection with policy metadata and vectors."""

    client = get_milvus_client()

    if client.has_collection(COLLECTION_NAME):
        print("Milvus collection already exists!")

        client.load_collection(
            collection_name=COLLECTION_NAME
        )

        return client

    schema = client.create_schema(
        auto_id=False,
        enable_dynamic_field=False
    )

    schema.add_field(
        field_name="chunk_id",
        datatype=DataType.VARCHAR,
        is_primary=True,
        max_length=200
    )

    schema.add_field(
        field_name="document_id",
        datatype=DataType.VARCHAR,
        max_length=200
    )

    schema.add_field(
        field_name="country",
        datatype=DataType.VARCHAR,
        max_length=100
    )

    schema.add_field(
        field_name="version",
        datatype=DataType.VARCHAR,
        max_length=50
    )

    schema.add_field(
        field_name="effective_date",
        datatype=DataType.VARCHAR,
        max_length=30
    )

    schema.add_field(
        field_name="audience",
        datatype=DataType.VARCHAR,
        max_length=100
    )

    schema.add_field(
        field_name="status",
        datatype=DataType.VARCHAR,
        max_length=30
    )

    schema.add_field(
        field_name="source",
        datatype=DataType.VARCHAR,
        max_length=500
    )

    schema.add_field(
        field_name="page_number",
        datatype=DataType.INT64
    )

    schema.add_field(
        field_name="text",
        datatype=DataType.VARCHAR,
        max_length=12000
    )

    schema.add_field(
        field_name="embedding",
        datatype=DataType.FLOAT_VECTOR,
        dim=EMBEDDING_DIMENSION
    )

    index_params = client.prepare_index_params()

    index_params.add_index(
        field_name="embedding",
        index_type="AUTOINDEX",
        metric_type="COSINE"
    )

    client.create_collection(
        collection_name=COLLECTION_NAME,
        schema=schema,
        index_params=index_params
    )

    print("Milvus collection created successfully!")

    client.load_collection(
        collection_name=COLLECTION_NAME
    )

    print("Milvus collection loaded successfully!")

    return client


def insert_chunks(embedded_chunks):
    """Insert or update embedded policy chunks in Milvus."""

    if not embedded_chunks:
        print("No chunks available to insert.")
        return 0

    client = get_milvus_client()

    if not client.has_collection(COLLECTION_NAME):
        raise RuntimeError(
            "Milvus collection does not exist. "
            "Run create_collection() first."
        )

    records = []

    for chunk in embedded_chunks:

        metadata = chunk["metadata"]

        page_number = metadata.get("page")

        if page_number is None:
            page_number = -1
        else:
            page_number = int(page_number) + 1

        records.append({
            "chunk_id": chunk["chunk_id"],
            "document_id": metadata["document_id"],
            "country": metadata["country"],
            "version": metadata["version"],
            "effective_date": metadata["effective_date"],
            "audience": metadata["audience"],
            "status": metadata["status"],
            "source": metadata["source"],
            "page_number": page_number,
            "text": chunk["text"],
            "embedding": chunk["embedding"]
        })

    result = client.upsert(
        collection_name=COLLECTION_NAME,
        data=records
    )

    print(
        f"Successfully stored {len(records)} chunks in Milvus!"
    )

    return result


def search_chunks(
    query_embedding: list,
    employee_country: str,
    employee_role: str,
    limit: int = 5
):
    """
    Search relevant policy chunks using vector similarity.

    Applies:
    1. Employee country restriction.
    2. Global policy inclusion.
    3. Employee audience restriction.
    4. Active policy restriction.
    """

    client = get_milvus_client()

    if not client.has_collection(COLLECTION_NAME):
        raise RuntimeError(
            "Milvus collection does not exist."
        )

    # Ensure collection is loaded before searching.
    client.load_collection(
        collection_name=COLLECTION_NAME
    )

    country = employee_country.strip().upper()
    role = employee_role.strip().lower()

    if role not in ("employee", "manager"):
        raise ValueError(
            "Role must be either employee or manager."
        )

    safe_country = (
        country.replace("\\", "\\\\")
        .replace('"', '\\"')
    )

    # Manager-specific policies are accessible only to managers.
    is_manager = role == "manager"

    if is_manager:
        audience_filter = (
            'audience in ["all_employees", "managers_only"]'
        )
    else:
        audience_filter = 'audience == "all_employees"'

    filter_expression = (
        f'(country == "{safe_country}" or country == "GLOBAL") '
        f'and status == "active" '
        f'and {audience_filter}'
    )

    results = client.search(
        collection_name=COLLECTION_NAME,
        data=[query_embedding],
        anns_field="embedding",
        limit=limit,
        filter=filter_expression,
        output_fields=[
            "chunk_id",
            "document_id",
            "country",
            "version",
            "effective_date",
            "audience",
            "status",
            "source",
            "page_number",
            "text"
        ]
    )

    print(
        f"Milvus search completed. "
        f"Retrieved {len(results[0]) if results else 0} results."
    )

    return results[0] if results else []
