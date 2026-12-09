
from uuid import uuid4

from policy_pilot.schemas.policy import PolicyMetadata

from policy_pilot.services.metadata_service import (
    validate_policy_metadata,
    get_missing_metadata_questions,
    complete_missing_metadata
)

from policy_pilot.services.policy_registration import register_policy

from policy_pilot.services.policy_ingestion_service import (
    ingest_policy_document
)


def handle_policy_metadata(
    metadata: PolicyMetadata,
    file_path: str,
    admin_data: dict = None,
    admin_confirmed: bool = False
):
    """
    Manage metadata completion, policy ingestion and registration.
    """

    # Step 1: Complete missing metadata
    if admin_data:
        metadata = complete_missing_metadata(
            metadata=metadata,
            admin_data=admin_data
        )
    else:
        metadata = validate_policy_metadata(metadata)

    # Step 2: Check missing metadata
    if metadata.missing_fields:

        questions = get_missing_metadata_questions(metadata)

        return {
            "status": "missing_metadata",
            "message": "Please provide the missing policy metadata.",
            "missing_fields": metadata.missing_fields,
            "questions": questions,
            "metadata": metadata.model_dump()
        }

    # Step 3: Require admin confirmation
    if not admin_confirmed:

        return {
            "status": "awaiting_confirmation",
            "message": "Please confirm policy registration.",
            "metadata": metadata.model_dump()
        }

    # Step 4: Generate a unique document ID
    document_id = str(uuid4())

    # Step 5: Prepare metadata for ingestion
    ingestion_metadata = metadata.model_dump()

    ingestion_metadata.update({
        "document_id": document_id,
        "status": "active"
    })

    # Step 6: Ingest document into Milvus
    ingestion_result = ingest_policy_document(
        file_path=file_path,
        metadata=ingestion_metadata
    )

    # Step 7: Register policy in SQLite
    registration_result = register_policy(
        metadata=metadata,
        file_path=file_path,
        admin_confirmed=True,
        document_id=document_id
    )

    return {
        "status": "registered",
        "message": registration_result["message"],
        "document_id": document_id,
        "total_chunks": ingestion_result["total_chunks"]
    }
