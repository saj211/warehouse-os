from backend.app.core.celery_app import celery_app


@celery_app.task(
    name="warehouse.diagnostic.add"
)
def add_numbers(a: int, b: int) -> int:

    return a + b


@celery_app.task(
    name="warehouse.diagnostic.ping"
)
def ping_worker() -> str:

    return "Warehouse OS worker is alive!"
