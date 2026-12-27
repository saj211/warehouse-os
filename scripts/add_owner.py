"""Give a registered user ownership of an organization that existed before logins.

Usage: python -m scripts.add_owner you@example.com ORGANIZATION_ID
"""
import sys
from uuid import UUID

from sqlalchemy import select

from backend.app import models  # noqa: F401
from backend.app.core.database import SessionLocal
from backend.app.models.membership import Membership
from backend.app.models.user import User

email, organization_id = sys.argv[1].lower(), UUID(sys.argv[2])
with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        sys.exit("No such user. Register in the web app first.")
    db.merge(Membership(organization_id=organization_id, user_id=user.id, role="owner"))
    db.commit()
    print("Done.")
