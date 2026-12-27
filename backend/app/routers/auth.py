import re
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import current_user
from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.security import create_token, hash_password, verify_password
from backend.app.models.membership import Membership
from backend.app.models.organization import Organization
from backend.app.models.user import User

router = APIRouter(prefix="/auth", tags=["Auth"])


class Login(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255)
    password: str = Field(min_length=8, max_length=128)


class Register(Login):
    full_name: str = Field(min_length=1, max_length=150)
    organization_name: str = Field(min_length=1, max_length=150)


def session_for(db: Session, user: User) -> dict:
    rows = db.execute(
        select(Organization.id, Organization.name, Membership.role)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == user.id, Organization.is_active.is_(True))
        .order_by(Organization.created_at)
    ).all()
    return {
        "token": create_token(user.id),
        "user": {"email": user.email, "full_name": user.full_name},
        "organizations": [{"id": str(r.id), "name": r.name, "role": r.role} for r in rows],
    }


@router.post("/register", status_code=201)
def register(data: Register, db: Session = Depends(get_db)):
    if not settings.allow_registration:
        raise HTTPException(403, "Registration is closed.")
    email = data.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "That email is already registered.")
    base = re.sub(r"[^a-z0-9]+", "-", data.organization_name.lower()).strip("-")[:60]
    user = User(email=email, full_name=data.full_name, password_hash=hash_password(data.password))
    org = Organization(name=data.organization_name,
                       slug=f"{base or 'org'}-{secrets.token_hex(4)}")
    db.add_all([user, org])
    db.flush()
    db.add(Membership(organization_id=org.id, user_id=user.id, role="owner"))
    db.commit()
    return session_for(db, user)


@router.post("/login")
def login(data: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not user.is_active or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password.")
    return session_for(db, user)


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return session_for(db, user)
