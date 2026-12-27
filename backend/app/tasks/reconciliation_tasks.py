import asyncio
import logging

from backend.app.core.celery_app import celery_app
from backend.app.core.database import SessionLocal

from backend.app.services.reconciliation_service import (
    reconcile_all_connections,
)


logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    name="warehouse.reconcile_all_connections",
    max_retries=3,
)
def reconcile_all_connections_task(self):
    """
    Periodically reconcile internal warehouse quantities
    against active WooCommerce connections.
    """

    db = SessionLocal()

    try:

        result = asyncio.run(
            reconcile_all_connections(db)
        )

        logger.info(
            "WooCommerce reconciliation completed: %s",
            result,
        )

        return result

    except Exception as exc:

        db.rollback()

        logger.exception(
            "WooCommerce reconciliation failed."
        )

        if self.request.retries >= self.max_retries:
            raise

        raise self.retry(
            exc=exc,
            countdown=300,
        )

    finally:
        db.close()
