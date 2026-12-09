
from pathlib import Path
from uuid import uuid4
import shutil
import traceback

from fastapi.concurrency import run_in_threadpool
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

from policy_pilot.main import (
    analyze_policy_document,
    answer_employee_query
)

from policy_pilot.schemas.policy import PolicyMetadata

from policy_pilot.services.policy_workflow import (
    handle_policy_metadata
)

from policy_pilot.database.operations import (
    add_employee,
    get_employee,
    get_all_employees,
    update_employee,
    delete_employee
)


app = FastAPI(
    title="PolicyPilot API",
    description="Multi-Country HR Policy Assistant Backend",
    version="1.0.0"
)


# Project directories
BASE_DIR = Path(__file__).resolve().parents[3]

POLICY_DIR = BASE_DIR / "data" / "policies"
POLICY_DIR.mkdir(parents=True, exist_ok=True)


# Temporary storage for pending policy uploads
app.state.pending_uploads = {}


# ---------------- REQUEST SCHEMAS ----------------

class AdminMetadataRequest(BaseModel):
    admin_data: dict


class EmployeeCreateRequest(BaseModel):
    employee_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    email: str = Field(min_length=1)
    country: str = Field(min_length=1)
    role: str = Field(min_length=1)


class EmployeeUpdateRequest(BaseModel):
    country: str = Field(min_length=1)
    role: str = Field(min_length=1)


class EmployeeLoginRequest(BaseModel):
    employee_id: str = Field(min_length=1)


class EmployeeQueryRequest(BaseModel):
    employee_id: str
    employee_question: str


# ---------------- HEALTH CHECK ----------------

@app.get("/health")
def health_check():
    return {
        "status": "success",
        "message": "PolicyPilot API is running."
    }


# ---------------- EMPLOYEE MANAGEMENT ----------------

@app.post("/employees")
def create_employee(request: EmployeeCreateRequest):
    """Create an employee record in SQLite."""

    employee_id = request.employee_id.strip()
    name = request.name.strip()
    email = request.email.strip().lower()
    country = request.country.strip().upper()
    role = request.role.strip().lower()

    if role not in ("employee", "manager"):
        raise HTTPException(
            status_code=400,
            detail="Role must be employee or manager."
        )

    try:
        add_employee(
            employee_id=employee_id,
            name=name,
            email=email,
            country=country,
            role=role
        )

        return {
            "status": "success",
            "message": "Employee added successfully.",
            "employee_id": employee_id
        }

    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            raise HTTPException(
                status_code=409,
                detail="Employee ID or email already exists."
            )

        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Could not create employee."
        )


@app.get("/employees")
def list_employees():
    """Get all employee records."""

    try:
        employees = get_all_employees()

        return {
            "status": "success",
            "total": len(employees),
            "employees": employees
        }

    except Exception:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Could not fetch employees."
        )


@app.get("/employees/{employee_id}")
def employee_details(employee_id: str):
    """Get employee details using employee ID."""

    employee = get_employee(employee_id.strip())

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found."
        )

    return {
        "status": "success",
        "employee": employee
    }


@app.put("/employees/{employee_id}")
def edit_employee(
    employee_id: str,
    request: EmployeeUpdateRequest
):
    """Update employee country and role."""

    country = request.country.strip().upper()
    role = request.role.strip().lower()

    if role not in ("employee", "manager"):
        raise HTTPException(
            status_code=400,
            detail="Role must be employee or manager."
        )

    try:
        result = update_employee(
            employee_id=employee_id.strip(),
            country=country,
            role=role
        )

        if result == "Employee not found":
            raise HTTPException(
                status_code=404,
                detail="Employee not found."
            )

        return {
            "status": "success",
            "message": "Employee updated successfully."
        }

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Could not update employee."
        )


@app.delete("/employees/{employee_id}")
def remove_employee(employee_id: str):
    """Delete an employee record."""

    try:
        result = delete_employee(employee_id.strip())

        if result == "Employee not found":
            raise HTTPException(
                status_code=404,
                detail="Employee not found."
            )

        return {
            "status": "success",
            "message": "Employee deleted successfully."
        }

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Could not delete employee."
        )


# ---------------- EMPLOYEE LOGIN ----------------

@app.post("/auth/login")
def employee_login(request: EmployeeLoginRequest):
    """
    Demo login using employee ID.

    This is an identification-only demo endpoint,
    not secure production authentication.
    """

    employee = get_employee(request.employee_id.strip())

    if not employee:
        raise HTTPException(
            status_code=401,
            detail="Invalid employee ID."
        )

    return {
        "status": "success",
        "message": "Employee login successful.",
        "employee": {
            "employee_id": employee["employee_id"],
            "name": employee["name"],
            "email": employee["email"],
            "country": employee["country"],
            "role": employee["role"]
        }
    }


# ---------------- EMPLOYEE POLICY QUERY ----------------

@app.post("/chat/query")
async def query_employee_policy(request: EmployeeQueryRequest):
    """Answer questions using employee details stored in SQLite."""

    if not request.employee_question.strip():
        raise HTTPException(
            status_code=400,
            detail="Employee question cannot be empty."
        )

    employee = get_employee(request.employee_id.strip())

    if not employee:
        raise HTTPException(
            status_code=401,
            detail="Employee not found. Please login first."
        )

    employee_country = employee["country"]
    employee_role = employee["role"]

    # DEBUG: Verify employee details fetched from SQLite
    print("\n========== EMPLOYEE DEBUG ==========")
    print("Employee ID:", employee["employee_id"])
    print("Employee Country:", employee_country)
    print("Employee Role:", employee_role)
    print("Employee Question:", request.employee_question)
    print("====================================\n")

    if employee_role.lower() not in ("employee", "manager"):
        raise HTTPException(
            status_code=400,
            detail="Invalid employee role in database."
        )

    try:
        result = await run_in_threadpool(
            answer_employee_query,
            employee_question=request.employee_question,
            employee_country=employee_country,
            employee_role=employee_role
        )

        return {
            "status": "success",
            "employee_id": employee["employee_id"],
            "employee_question": request.employee_question,
            "employee_country": employee_country,
            "employee_role": employee_role,
            "answer": result
        }

    except Exception as error:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=f"Policy query failed: {str(error)}"
        )


# ---------------- POLICY UPLOAD ----------------

@app.post("/policies/upload")
async def upload_policy(file: UploadFile = File(...)):
    """Upload and analyze an HR policy document."""

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="File name is required."
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported."
        )

    upload_id = str(uuid4())
    filename = f"{upload_id}{extension}"
    file_path = POLICY_DIR / filename

    try:
        # Step 1: Save uploaded document
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Step 2: Execute Document Analyzer Crew
        metadata = await run_in_threadpool(
            analyze_policy_document,
            file_path=str(file_path)
        )

        # Step 3: Start metadata workflow
        result = handle_policy_metadata(
            metadata=metadata,
            file_path=str(file_path),
            admin_confirmed=False
        )

        # Step 4: Store pending upload information
        app.state.pending_uploads[upload_id] = {
            "file_path": str(file_path),
            "filename": filename,
            "metadata": result["metadata"]
        }

        return {
            "upload_id": upload_id,
            "filename": filename,
            **result
        }

    except Exception as error:
        traceback.print_exc()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Policy upload failed: {str(error)}"
        )

    finally:
        await file.close()


# ---------------- POLICY METADATA ----------------

@app.post("/policies/{upload_id}/metadata")
def complete_policy_metadata(
    upload_id: str,
    request: AdminMetadataRequest
):
    """Complete missing policy metadata using admin input."""

    pending = app.state.pending_uploads.get(upload_id)

    if not pending:
        raise HTTPException(
            status_code=404,
            detail="Pending policy upload not found."
        )

    try:
        metadata = PolicyMetadata.model_validate(
            pending["metadata"]
        )

        result = handle_policy_metadata(
            metadata=metadata,
            file_path=pending["file_path"],
            admin_data=request.admin_data,
            admin_confirmed=False
        )

        pending["metadata"] = result["metadata"]

        return {
            "upload_id": upload_id,
            **result
        }

    except Exception as error:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=f"Metadata completion failed: {str(error)}"
        )


# ---------------- POLICY CONFIRMATION ----------------

@app.post("/policies/{upload_id}/confirm")
def confirm_policy_registration(upload_id: str):
    """Confirm policy registration and start ingestion."""

    pending = app.state.pending_uploads.get(upload_id)

    if not pending:
        raise HTTPException(
            status_code=404,
            detail="Pending policy upload not found."
        )

    try:
        metadata = PolicyMetadata.model_validate(
            pending["metadata"]
        )

        result = handle_policy_metadata(
            metadata=metadata,
            file_path=pending["file_path"],
            admin_confirmed=True
        )

        if result["status"] == "registered":
            app.state.pending_uploads.pop(upload_id, None)

        return {
            "upload_id": upload_id,
            **result
        }

    except Exception as error:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=f"Policy registration failed: {str(error)}"
        )
