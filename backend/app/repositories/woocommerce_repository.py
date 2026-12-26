from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.woocommerce_connection import (
    WooCommerceConnection
)


def get_woocommerce_connection(
    db: Session,
    organization_id: UUID,
    connection_id: UUID
):

    return db.scalar(
        select(WooCommerceConnection).where(
            WooCommerceConnection.id == connection_id,
            WooCommerceConnection.organization_id
                == organization_id,
            WooCommerceConnection.is_active.is_(True)
        )
    )

