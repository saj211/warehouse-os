from uuid import UUID

from backend.app.core.celery_app import celery_app
from backend.app.core.database import SessionLocal

from backend.app.services.webhook_service import (
    process_woocommerce_event
)


@celery_app.task(
    bind=True,
    name="warehouse.process_woocommerce_event",
    max_retries=5
)
def process_woocommerce_event_task(
    self,
    event_id: str
):

    db = SessionLocal()

    try:

        result = process_woocommerce_event(
            db=db,
            event_id=UUID(event_id)
        )

        return result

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