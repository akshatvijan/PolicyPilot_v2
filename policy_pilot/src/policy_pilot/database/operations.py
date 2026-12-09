
from policy_pilot.database.db import get_connection


# ---------------- EMPLOYEE OPERATIONS ----------------

def add_employee(employee_id, name, email, country, role):
    """Add a new employee."""

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO employees
            (employee_id, name, email, country, role)
            VALUES (?, ?, ?, ?, ?)
        """, (employee_id, name, email, country, role))

        conn.commit()

    return "Employee added successfully"


def get_employee(employee_id):
    """Get employee by ID."""

    with get_connection() as conn:
        employee = conn.execute("""
            SELECT *
            FROM employees
            WHERE employee_id = ?
        """, (employee_id,)).fetchone()

    return dict(employee) if employee else None


def get_all_employees():
    """Get all employees."""

    with get_connection() as conn:
        employees = conn.execute("""
            SELECT *
            FROM employees
        """).fetchall()

    return [dict(employee) for employee in employees]


def update_employee(employee_id, country=None, role=None):
    """Update employee country or role."""

    with get_connection() as conn:

        employee = conn.execute("""
            SELECT *
            FROM employees
            WHERE employee_id = ?
        """, (employee_id,)).fetchone()

        if not employee:
            return "Employee not found"

        new_country = country if country is not None else employee["country"]
        new_role = role if role is not None else employee["role"]

        conn.execute("""
            UPDATE employees
            SET country = ?, role = ?
            WHERE employee_id = ?
        """, (new_country, new_role, employee_id))

        conn.commit()

    return "Employee updated successfully"


def delete_employee(employee_id):
    """Delete an employee."""

    with get_connection() as conn:
        cursor = conn.execute("""
            DELETE FROM employees
            WHERE employee_id = ?
        """, (employee_id,))

        conn.commit()

    return "Employee deleted successfully" if cursor.rowcount else "Employee not found"


# ---------------- POLICY OPERATIONS ----------------

def add_policy(
    document_id,
    title,
    country,
    version,
    effective_date,
    audience,
    file_path,
    status="active"
):
    """Register a new HR policy."""

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO policies (
                document_id, title, country, version,
                effective_date, audience, status, file_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            document_id, title, country, version,
            effective_date, audience, status, file_path
        ))

        conn.commit()

    return "Policy added successfully"


def get_policy(document_id):
    """Get policy by document ID."""

    with get_connection() as conn:
        policy = conn.execute("""
            SELECT *
            FROM policies
            WHERE document_id = ?
        """, (document_id,)).fetchone()

    return dict(policy) if policy else None


def get_active_policies(country):
    """Get active policies for a country."""

    with get_connection() as conn:
        policies = conn.execute("""
            SELECT *
            FROM policies
            WHERE country = ?
              AND status = 'active'
        """, (country,)).fetchall()

    return [dict(policy) for policy in policies]


def update_policy_status(document_id, status):
    """Update policy status."""

    allowed_statuses = {"active", "superseded", "withdrawn"}

    if status not in allowed_statuses:
        raise ValueError("Invalid policy status")

    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE policies
            SET status = ?
            WHERE document_id = ?
        """, (status, document_id))

        conn.commit()

    return "Policy status updated" if cursor.rowcount else "Policy not found"


def delete_policy(document_id):
    """Delete a policy from registry."""

    with get_connection() as conn:
        cursor = conn.execute("""
            DELETE FROM policies
            WHERE document_id = ?
        """, (document_id,))

        conn.commit()

    return "Policy deleted successfully" if cursor.rowcount else "Policy not found"
