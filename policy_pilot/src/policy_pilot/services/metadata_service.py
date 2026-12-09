
import re

from policy_pilot.schemas.policy import PolicyMetadata


REQUIRED_FIELDS = [
    "title",
    "country",
    "version",
    "effective_date",
    "audience"
]


def normalize_audience(audience: str) -> str:
    """Normalize audience values into a consistent format."""

    if not audience or not audience.strip():
        return audience

    normalized = re.sub(
        r"[\s-]+",
        "_",
        audience.strip().lower()
    )

    # Handle common audience variations
    audience_mapping = {
        "all_employee": "all_employees",
        "all_employees": "all_employees",
        "employee": "all_employees",
        "employees": "all_employees",
        "manager": "managers_only",
        "managers": "managers_only",
        "manager_only": "managers_only",
        "managers_only": "managers_only"
    }

    return audience_mapping.get(normalized, normalized)


def validate_policy_metadata(
    metadata: PolicyMetadata
) -> PolicyMetadata:
    """Validate required fields and normalize metadata."""

    # Normalize audience before validation
    if metadata.audience:
        metadata.audience = normalize_audience(
            metadata.audience
        )

    missing_fields = []

    for field in REQUIRED_FIELDS:
        value = getattr(metadata, field)

        if value is None or not str(value).strip():
            missing_fields.append(field)

    metadata.missing_fields = missing_fields

    return metadata


def get_missing_metadata_questions(
    metadata: PolicyMetadata
) -> dict:
    """Prepare only the fields that the admin needs to provide."""

    metadata = validate_policy_metadata(metadata)

    questions = {}

    field_questions = {
        "title": "What is the policy title?",
        "country": "Which country does this policy apply to?",
        "version": "What is the policy version?",
        "effective_date": "What is the effective date?",
        "audience": "Who is the intended audience?"
    }

    for field in metadata.missing_fields:
        questions[field] = field_questions[field]

    return questions


def complete_missing_metadata(
    metadata: PolicyMetadata,
    admin_data: dict
) -> PolicyMetadata:
    """Fill missing metadata using admin-provided values."""

    for field in REQUIRED_FIELDS:

        current_value = getattr(metadata, field)

        if current_value is None or not str(current_value).strip():

            admin_value = admin_data.get(field)

            if admin_value is not None and str(admin_value).strip():

                if field == "audience":
                    admin_value = normalize_audience(
                        admin_value
                    )

                setattr(metadata, field, admin_value)

    return validate_policy_metadata(metadata)
