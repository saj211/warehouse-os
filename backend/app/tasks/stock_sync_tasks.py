import asyncio

from uuid import UUID

from celery import Task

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
    self: Task,
    outbox_event_id: str
):

    db = SessionLocal()

    try:
        return asyncio.run(
            synchronize_stock_event(
                db=db,
                outbox_event_id=UUID(outbox_event_id)
            )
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


@celery_app.task(
    name="warehouse.reconcile_all_connections"
)
def reconcile_all_connections_task():

    from backend.app.services.reconciliation_service import (
        reconcile_all_connections
    )

    db = SessionLocal()

    try:
        return asyncio.run(
            reconcile_all_connections(db)
        )

    finally:
        db.close()
