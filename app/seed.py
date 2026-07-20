"""Org + first-interviewer creation. No self-serve signup in slice 1 (per
DECISIONS.md — platform-first go-ahead was scoped without a public signup
flow); this is the one way to create a tenant. Shared by the CLI entry point
and by test fixtures so both exercise the identical path."""

from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import Org, User


def seed_org(db: Session, *, org_name: str, admin_email: str, admin_password: str) -> tuple[Org, User]:
    org = Org(name=org_name)
    db.add(org)
    db.flush()  # assign org.id before the FK reference below

    user = User(org_id=org.id, email=admin_email, hashed_password=hash_password(admin_password))
    db.add(user)
    db.commit()
    db.refresh(org)
    db.refresh(user)
    return org, user


def main() -> None:
    import argparse

    from app.db import Base, SessionLocal, engine

    parser = argparse.ArgumentParser(description="Create an org and its first interviewer.")
    parser.add_argument("--org-name", required=True)
    parser.add_argument("--admin-email", required=True)
    parser.add_argument("--admin-password", required=True)
    args = parser.parse_args()

    # CLI entry point, so unlike app.main it can't rely on the FastAPI app
    # module having already run create_all() at import time.
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        org, user = seed_org(
            db, org_name=args.org_name, admin_email=args.admin_email, admin_password=args.admin_password
        )
        print(f"Created org {org.id} ({org.name}) with admin user {user.id} ({user.email})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
