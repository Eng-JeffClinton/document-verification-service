"""
One-off CLI to bootstrap the first platform administrator account.

Usage (from backend/, with the venv active):
    python scripts/create_platform_admin.py --name "Jeff Alongamoh" --email admin@docverify.local --password "ChangeMe123!"
"""

import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))  # backend/ on the path

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.enums import StaffRole
from app.models.user import StaffUser


def main():
    parser = argparse.ArgumentParser(description="Create the first platform administrator")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        existing = db.scalar(select(StaffUser).where(StaffUser.email == args.email))
        if existing:
            print(f"A staff user with email {args.email} already exists (role={existing.role.value}).")
            return

        admin = StaffUser(
            institution_id=None,
            full_name=args.name,
            email=args.email,
            hashed_password=hash_password(args.password),
            role=StaffRole.PLATFORM_ADMIN,
        )
        db.add(admin)
        db.commit()
        print(f"Platform admin created: {args.email}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
