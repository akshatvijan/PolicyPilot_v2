
import json
import re
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables before importing project modules
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

from policy_pilot.crew import PolicyPilot
from policy_pilot.ingestion.parser import load_document
from policy_pilot.schemas.policy import PolicyMetadata
from policy_pilot.services.metadata_service import validate_policy_metadata


# ==========================================
# DOCUMENT ANALYSIS
# ==========================================

def analyze_policy_document(file_path: str):
    """Analyze an uploaded HR policy document."""

    file_path = Path(file_path)

    documents = load_document(file_path)

    if not documents:
        raise ValueError(
            "No content extracted from the document."
        )

    document_content = "\n\n".join(
        document.page_content for document in documents
    )

    if not document_content.strip():
        raise ValueError(
            "No readable text extracted from the document."
        )

    policy_pilot = PolicyPilot()

    result = policy_pilot.document_crew().kickoff(
        inputs={
            "document_content": document_content,
            "policy_metadata": {}
        }
    )

    if isinstance(result.pydantic, PolicyMetadata):
        metadata = result.pydantic
    elif result.json_dict:
        metadata = PolicyMetadata.model_validate(result.json_dict)
    else:
        raw_output = result.raw

        if not raw_output:
            raise ValueError(
                "Document Analyzer returned empty output."
            )

        try:
            start = raw_output.find("{")
            end = raw_output.rfind("}") + 1

            if start == -1 or end == 0:
                raise ValueError(
                    "No JSON object found in agent output."
                )

            metadata_dict = json.loads(
                raw_output[start:end]
            )

        except (json.JSONDecodeError, ValueError) as error:
            raise ValueError(
                f"Could not extract valid metadata JSON: {error}"
            ) from error

        metadata = PolicyMetadata.model_validate(
            metadata_dict
        )

    metadata = validate_policy_metadata(metadata)

    return metadata


# ==========================================
# COMPLIANCE STATUS EXTRACTION
# ==========================================

def extract_compliance_status(compliance_report: str):
    """Extract an explicit compliance review status."""

    if not compliance_report:
        return None

    normalized_report = re.sub(
        r"[*_`#]",
        "",
        compliance_report
    )

    # Check explicit status labels first
    status_match = re.search(
        r"review\s*status\s*:\s*"
        r"(needs[\s_-]*revision|approved)\b",
        normalized_report,
        re.IGNORECASE
    )

    if status_match:

        status = status_match.group(1).upper()

        if status == "APPROVED":
            return "APPROVED"

        return "NEEDS_REVISION"

    # Do not infer approval from an incidental use of "approved"
    return None


# ==========================================
# EMPLOYEE POLICY QUERY
# ==========================================

def answer_employee_query(
    employee_question: str,
    employee_country: str,
    employee_role: str
):
    """Execute the Query Crew and return its verified answer."""

    policy_pilot = PolicyPilot()

    policy_pilot.configure_employee_context(
        employee_country=employee_country,
        employee_role=employee_role
    )

    result = policy_pilot.query_crew().kickoff(
        inputs={
            "employee_question": employee_question,
            "employee_country": employee_country,
            "employee_role": employee_role
        }
    )

    # Validate task outputs
    if len(result.tasks_output) < 3:
        raise ValueError(
            "Query Crew did not complete all three tasks."
        )

    # Task 2: HR Policy Expert answer
    hr_answer = result.tasks_output[1].raw

    if not hr_answer:
        raise ValueError(
            "HR Policy Expert returned an empty answer."
        )

    # Task 3: Compliance Reviewer report
    compliance_report = result.tasks_output[2].raw

    if not compliance_report:
        raise ValueError(
            "Compliance Reviewer returned an empty report."
        )

    print("\n========== HR EXPERT ANSWER ==========")
    print(hr_answer)

    print("\n========== COMPLIANCE REVIEW REPORT ==========")
    print(compliance_report)

    # Extract explicit review status
    review_status = extract_compliance_status(
        compliance_report
    )

    print("\n========== COMPLIANCE STATUS ==========")
    print(review_status)

    if review_status is None:
        raise ValueError(
            "Could not determine compliance review status. "
            "Check the terminal for the complete compliance report."
        )

    # Never expose an unapproved answer
    if review_status == "NEEDS_REVISION":

        return {
            "review_status": "NEEDS_REVISION",
            "message": (
                "The generated answer requires further compliance "
                "review. Please check the compliance report."
            )
        }

    # Return answer only after explicit approval
    cleaned_answer = re.sub(
        r"^\s*#{1,6}\s*HR Policy Expert(?:'s)? Answer\s*\n+",
        "",
        hr_answer,
        flags=re.IGNORECASE,
    ).strip()

    return {
        "review_status": "APPROVED",
        "answer": cleaned_answer or hr_answer
    }
