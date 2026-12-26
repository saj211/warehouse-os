from fastapi import APIRouter, HTTPException

from sqlalchemy import text
from redis import Redis

from backend.app.core.database import engine
from backend.app.core.config import settings


router = APIRouter(
    prefix="/health",
    tags=["Health"]
)


@router.get("/live")
def liveness():

    return {
        "status": "alive",
        "application": settings.app_name
    }


@router.get("/ready")
def readiness():

    try:

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        redis_client = Redis.from_url(
            settings.celery_broker_url,
            socket_connect_timeout=2,
            socket_timeout=2
        )

        try:
            redis_client.ping()
        finally:
            redis_client.close()

        return {
            "status": "ready",
            "database": "connected",
            "redis": "connected"
        }

    except Exception:

        raise HTTPException(
            status_code=503,
            detail={
                "status": "not_ready",
                "message": "Required dependencies unavailable"
            }
        )
