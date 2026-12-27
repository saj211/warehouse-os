"""Who is calling, and may they touch this organization?"""
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import read_token
from backend.app.models.membership import Membership
from backend.app.models.organization import Organization
from backend.app.models.user import User

bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    user_id = read_token(credentials.credentials) if credentials else None
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(401, "Please sign in.")
    return user


def require_member(
    organization_id: UUID,
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Membership:
    membership = db.scalar(
        select(Membership).join(Organization).where(
            Membership.organization_id == organization_id,
            Membership.user_id == user.id,
            Organization.is_active.is_(True),
        ))
    if membership is None:
        # 404, not 403: don't reveal which organization IDs exist.
        raise HTTPException(404, "Organization not found.")
    path = request.url.path
    writing = request.method not in ("GET", "HEAD") and not path.endswith("/assistant/chat")
    if writing and membership.role == "viewer":
        raise HTTPException(403, "Your role is read-only.")
    if writing and "/woocommerce/" in path and membership.role not in ("owner", "admin"):
        raise HTTPException(403, "Only owners and admins can manage store connections.")
    return membership
