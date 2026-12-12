"""
Create DEMO companies and user accounts, and assign the demo looms to companies.

Run once (safe to run again; it never overwrites existing data):

    python seed_auth.py

Demo setup:
    ABC Textiles       -> LOOM-001, LOOM-002, LOOM-003
    XYZ Weaving Mills  -> LOOM-004   (second company, to demonstrate data isolation)

All demo accounts share one password. Change it with the SEED_PASSWORD
environment variable before running, and never use these accounts on a
real deployment.
"""

import os

from database.connection import SessionLocal
from database.tables import create_all_tables
from models.company import Company
from models.machine import Machine
from models.user import COMPANY_ADMIN, OPERATOR, SUPER_ADMIN, TECHNICIAN, User
from security.passwords import MIN_PASSWORD_LENGTH, hash_password

DEMO_PASSWORD = os.environ.get("SEED_PASSWORD", "SumaTex@2026")

COMPANIES = {
    "ABC Textiles": {
        "contact": "Line A, demo factory",
        "machines": ["LOOM-001", "LOOM-002", "LOOM-003"],
    },
    "XYZ Weaving Mills": {
        "contact": "Second demo company (isolation test)",
        "machines": ["LOOM-004"],
    },
}

USERS = [
    # (name, email, role, company name or None)
    ("Platform Admin",   "superadmin@sumatex.local",  SUPER_ADMIN,   None),
    ("ABC Admin",        "admin@abc.local",           COMPANY_ADMIN, "ABC Textiles"),
    ("ABC Technician",   "technician@abc.local",      TECHNICIAN,    "ABC Textiles"),
    ("ABC Operator",     "operator@abc.local",        OPERATOR,      "ABC Textiles"),
    ("XYZ Admin",        "admin@xyz.local",           COMPANY_ADMIN, "XYZ Weaving Mills"),
]


def seed_auth() -> None:
    if len(DEMO_PASSWORD) < MIN_PASSWORD_LENGTH:
        raise SystemExit(f"SEED_PASSWORD must be at least {MIN_PASSWORD_LENGTH} characters.")

    create_all_tables()
    db = SessionLocal()
    try:
        company_ids = {}
        for name, info in COMPANIES.items():
            c = db.query(Company).filter_by(name=name).first()
            if c is None:
                c = Company(name=name, contact_information=info["contact"])
                db.add(c)
                db.flush()
                print(f"  + company   {name}")
            company_ids[name] = c.id

            for machine_id in info["machines"]:
                m = db.query(Machine).filter_by(machine_id=machine_id).first()
                if m is None:
                    print(f"  ! machine   {machine_id} not found (run seed.py first)")
                elif m.company_id is None:
                    m.company_id = c.id
                    print(f"  + assigned  {machine_id} -> {name}")

        for name, email, role, company in USERS:
            if db.query(User).filter_by(email=email).first():
                continue
            db.add(User(
                name=name,
                email=email,
                password_hash=hash_password(DEMO_PASSWORD),
                role=role,
                company_id=company_ids[company] if company else None,
            ))
            print(f"  + user      {email:<28} {role}")

        db.commit()
    finally:
        db.close()

    print("\nDemo login accounts (DEMO ONLY):")
    for _, email, role, company in USERS:
        print(f"  {email:<28} {role:<14} {company or 'all companies'}")
    print(f"  password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    seed_auth()
