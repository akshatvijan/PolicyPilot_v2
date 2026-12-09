
from policy_pilot.database.db import get_connection


FIRST_NAMES = [
    "Aarav", "Arjun", "Rahul", "Rohan", "Vivaan",
    "Aditya", "Ishaan", "Kabir", "Aanya", "Diya",
    "Priya", "Ananya", "Neha", "Simran", "Meera",
    "John", "David", "Michael", "Daniel", "Emma",
    "Olivia", "Sophia", "James", "Lucas", "Noah",
]

LAST_NAMES = [
    "Sharma", "Verma", "Singh", "Patel", "Gupta",
    "Kumar", "Malhotra", "Kapoor", "Mehta", "Joshi",
    "Brown", "Smith", "Wilson", "Taylor", "Anderson",
    "Miller", "Thomas", "Martin", "Clark", "Lewis",
    "Walker", "Hall",
]

COUNTRIES = ["INDIA", "GERMANY", "UNITED STATES", "UNITED KINGDOM"]


def seed_employees():
    employees = []

    # Generate 550 unique demo employees
    for number in range(1, 551):
        first_name = FIRST_NAMES[(number - 1) % len(FIRST_NAMES)]
        last_name = LAST_NAMES[(number - 1) // len(FIRST_NAMES)]

        employee_id = f"EMP{number:03d}"
        name = f"{first_name} {last_name}"
        email = f"{first_name.lower()}.{last_name.lower()}{number:03d}@example.com"

        country = COUNTRIES[(number - 1) % len(COUNTRIES)]
        role = "manager" if number % 10 == 0 else "employee"

        employees.append((
            employee_id,
            name,
            email,
            country,
            role
        ))

    with get_connection() as conn:
        conn.executemany("""
            INSERT OR IGNORE INTO employees
            (employee_id, name, email, country, role)
            VALUES (?, ?, ?, ?, ?)
        """, employees)

        conn.commit()

        total = conn.execute("""
            SELECT COUNT(*) FROM employees
        """).fetchone()[0]

    print("Employee ingestion completed!")
    print(f"Generated employees: {len(employees)}")
    print(f"Total employees in database: {total}")


if __name__ == "__main__":
    seed_employees()
