
from policy_pilot.ingestion.pipeline import ingest_document
from policy_pilot.ingestion.embedder import embed_chunks

from policy_pilot.vector_store.milvus_store import (
    create_collection,
    insert_chunks
)


def ingest_policy_document(
    file_path: str,
    metadata: dict
):
    """
    Complete policy ingestion workflow.

    1. Parse and chunk the document.
    2. Generate embeddings.
    3. Create or reuse Milvus collection.
    4. Insert chunks into Milvus.
    """

    # Step 1: Create document chunks
    chunks = ingest_document(
        file_path=file_path,
        policy_metadata=metadata
    )

    if not chunks:
        raise ValueError("No document chunks generated.")

    # Step 2: Generate embeddings
    embedded_chunks = embed_chunks(chunks)

    if not embedded_chunks:
        raise ValueError("Embedding generation failed.")

    # Step 3: Create or reuse Milvus collection
    create_collection()

    # Step 4: Store embedded chunks in Milvus
    result = insert_chunks(embedded_chunks)

    return {
        "status": "success",
        "document_id": metadata["document_id"],
        "total_chunks": len(embedded_chunks),
        "message": "Policy document ingested successfully."
    }
