
from celery import Celery
from celery.schedules import crontab

from backend.app.core.config import settings


celery_app = Celery(
    "warehouse_os",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)


celery_app.conf.update(

    imports=(
        "backend.app.tasks.diagnostic",
        "backend.app.tasks.webhook_tasks",
        "backend.app.tasks.stock_sync_tasks",
        "backend.app.tasks.reconciliation_tasks",
    ),

    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    timezone="UTC",
    enable_utc=True,

    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,

    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
)


celery_app.conf.beat_schedule = {

    "dispatch-stuck-webhooks": {
        "task": "warehouse.webhook.dispatch_stuck",
        "schedule": 120.0,
    },

    "dispatch-pending-stock-sync": {
        "task": "warehouse.stock.dispatch_pending",
        "schedule": 60.0,
    },

    "reconcile-woocommerce-stock": {
        "task": "warehouse.reconcile_all_connections",
        "schedule": crontab(minute=0),
    },

}
