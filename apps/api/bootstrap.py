"""Create the first firm and partner user, and print a ready-to-use API token.

    python -m apps.api.bootstrap --firm "My CA Firm" --username partner --password secret

Use --role partner|ca|staff. Run this once after installing, before starting the API.
"""

from __future__ import annotations

import argparse

from sqlalchemy import select

from apps.api.auth import hash_password, issue_token
from apps.api.db import Base, SessionLocal, engine
from apps.api.models import Firm, User, new_id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--firm", required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--role", default="partner", choices=["partner", "ca", "staff"])
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == args.username)):
            raise SystemExit(f"User '{args.username}' already exists; choose another username")
        firm = Firm(id=new_id(), name=args.firm)
        user = User(id=new_id(), firm_id=firm.id, username=args.username,
                    password_hash=hash_password(args.password), role=args.role)
        db.add_all([firm, user])
        db.commit()
        token = issue_token(user, db)
    print(f"Firm id : {firm.id}")
    print(f"Token   : {token}")
    print("Export it:  $env:GST_TOKEN='" + token + "'")
    print("Then start the API:  uvicorn apps.api.main:app --reload")


if __name__ == "__main__":
    main()
