
import re
from pathlib import Path

from langchain_core.documents import Document

from policy_pilot.ingestion.parser import load_document
from policy_pilot.ingestion.chunker import split_documents
from policy_pilot.services.metadata_service import normalize_audience


CLAUSE_START_PATTERN = re.compile(r"^\d+(?:\.\d+)*\.?\s+")


def get_chunk_audience(text, default_audience):
    """
    Assign audience based on explicit policy wording.
    Falls back to document-level audience when unclear.
    """

    text_lower = text.lower()

    manager_indicators = [
        "managers should",
        "manager should",
        "managers must",
        "manager must",
        "managers are responsible",
        "manager is responsible",
        "manager's responsibility",
        "manager responsibilities",
        "managers-only",
        "managers only",
        "for manager use",
        "intended only for managers",
        "intended only for people managers",
        "manager approval procedure",
        "managers need to",
        "manager needs to",
        "managers are expected",
    ]

    if any(indicator in text_lower for indicator in manager_indicators):
        return "managers_only"

    return default_audience


def _split_into_audience_docs(documents, default_audience):
    """
    Separate manager-directed clauses from employee clauses within
    all-employee documents before chunking, merging adjacent blocks
    with the same audience so retrieval stays cohesive.
    """

    if default_audience == "managers_only":
        return [
            Document(
                page_content=doc.page_content,
                metadata={**doc.metadata, "audience": "managers_only"},
            )
            for doc in documents
        ]

    audience_docs = []

    for doc in documents:
        blocks = []
        current_lines = []

        for line in doc.page_content.splitlines():
            stripped = line.strip()
            if not stripped:
                if current_lines:
                    blocks.append("\n".join(current_lines))
                    current_lines = []
                continue

            if CLAUSE_START_PATTERN.match(stripped) and current_lines:
                blocks.append("\n".join(current_lines))
                current_lines = [line]
            else:
                current_lines.append(line)

        if current_lines:
            blocks.append("\n".join(current_lines))

        grouped = []
        for block in blocks:
            block_audience = get_chunk_audience(block, default_audience)
            if grouped and grouped[-1][0] == block_audience:
                grouped[-1][1].append(block)
            else:
                grouped.append((block_audience, [block]))

        for block_audience, block_texts in grouped:
            audience_docs.append(
                Document(
                    page_content="\n".join(block_texts),
                    metadata={**doc.metadata, "audience": block_audience},
                )
            )

    return audience_docs


def ingest_document(file_path, policy_metadata):
    """
    Load a policy document, split it into chunks,
    and attach policy metadata to every chunk.
    """

    file_path = Path(file_path)

    required_fields = [
        "document_id",
        "country",
        "version",
        "effective_date",
        "audience",
        "status"
    ]

    for field in required_fields:
        if field not in policy_metadata:
            raise ValueError(f"Missing metadata field: {field}")

    country = policy_metadata["country"]

    if not isinstance(country, str) or not country.strip():
        raise ValueError("Valid country is required.")

    policy_metadata = policy_metadata.copy()
    policy_metadata["country"] = country.strip().upper()
    policy_metadata["audience"] = normalize_audience(
        str(policy_metadata["audience"])
    )

    # Step 1: Load document
    documents = load_document(file_path)

    if not documents:
        raise ValueError("No content extracted from document")

    # Step 2: Separate employee vs manager clauses before chunking
    audience_docs = _split_into_audience_docs(
        documents=documents,
        default_audience=policy_metadata["audience"],
    )

    # Step 3: Split into chunks
    chunks = split_documents(audience_docs)

    # Step 4: Attach metadata to every chunk
    for index, chunk in enumerate(chunks):

        chunk_audience = chunk.metadata.get(
            "audience",
            get_chunk_audience(
                text=chunk.page_content,
                default_audience=policy_metadata["audience"],
            ),
        )

        chunk.metadata.update(policy_metadata)

        chunk.metadata["audience"] = chunk_audience
        chunk.metadata["source"] = file_path.name

        chunk.metadata["chunk_id"] = (
            f"{policy_metadata['document_id']}_{index}"
        )

    return chunks
