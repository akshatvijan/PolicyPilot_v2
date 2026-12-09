
from uuid import uuid4

from policy_pilot.schemas.policy import PolicyMetadata
from policy_pilot.services.metadata_service import validate_policy_metadata
from policy_pilot.database.operations import add_policy


def register_policy(
    metadata: PolicyMetadata,
    file_path: str,
    admin_confirmed: bool = False,
    document_id: str = None
):
    """Register a policy in SQLite after successful ingestion and confirmation."""

    metadata = validate_policy_metadata(metadata)

    # Check for missing metadata
    if metadata.missing_fields:
        raise ValueError(
            f"Missing required fields: {metadata.missing_fields}"
        )

    # Require admin confirmation
    if not admin_confirmed:
        raise ValueError(
            "Admin confirmation is required before policy registration."
        )

    # Generate ID if one was not provided
    if document_id is None:
        document_id = str(uuid4())

    # Insert policy metadata into SQLite
    add_policy(
        document_id=document_id,
        title=metadata.title,
        country=metadata.country,
        version=metadata.version,
        effective_date=metadata.effective_date,
        audience=metadata.audience,
        file_path=file_path,
        status="active"
    )

    return {
        "document_id": document_id,
        "message": "Policy registered successfully."
    }
