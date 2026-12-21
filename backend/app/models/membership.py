from datetime import datetime
import uuid
from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func,
    Uuid
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class Membership(Base):

    __tablename__ = "memberships"

    __table_args__ = (
        CheckConstraint(
            "role IN ('owner', 'admin', 'manager', 'staff', 'viewer')",
            name="valid_membership_role"
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="staff",
        server_default="staff"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
