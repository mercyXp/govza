"""Administrative CLI utilities for GovZa Voice backend."""

import argparse
import sys
from sqlalchemy import select

from app.core.security import hash_password
from app.db.seed import run_seed
from app.db.session import SessionLocal
from app.models import User


def cmd_seed() -> None:
    with SessionLocal() as db:
        run_seed(db)
    print("Seed completed successfully.")


def cmd_reset_password(email: str, password: str) -> None:
    if len(password) < 8:
        print("Password must be at least 8 characters.", file=sys.stderr)
        sys.exit(1)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email.lower()))
        if not user:
            print(f"No user found with email {email}", file=sys.stderr)
            sys.exit(1)
        user.password_hash = hash_password(password)
        user.reset_token_hash = None
        user.reset_token_expires_at = None
        db.commit()
    print(f"Password updated for {email}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="GovZa Voice management CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="Run idempotent database seeders and admin bootstrap")

    rp = sub.add_parser("reset-admin-password", help="Securely reset an admin user's password")
    rp.add_argument("--email", required=True)
    rp.add_argument("--password", required=True)

    args = parser.parse_args()
    if args.command == "seed":
        cmd_seed()
    elif args.command == "reset-admin-password":
        cmd_reset_password(args.email, args.password)


if __name__ == "__main__":
    main()
