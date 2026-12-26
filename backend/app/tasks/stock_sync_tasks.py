from uuid import UUID

from backend.app.core.celery_app import celery_app
from backend.app.core.database import SessionLocal

from backend.app.services.stock_sync_service import (
    synchronize_stock_event
)


@celery_app.task(
    bind=True,
    name="warehouse.synchronize_stock",
    max_retries=5
)
def synchronize_stock_task(
    self,
    outbox_event_id: str
):

    db = SessionLocal()

    try:

        return synchronize_stock_event(
            db=db,
            outbox_event_id=UUID(outbox_event_id)
        )

    except Exception as exc:

        db.rollback()

        raise self.retry(
            exc=exc,
            countdown=min(
                30 * (2 ** self.request.retries),
                900
            )
        )

    finally:

        db.close()
