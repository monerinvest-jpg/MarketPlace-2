"""
Celery application and background task definitions.
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "marketplace",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Moscow",
    enable_utc=True,
    beat_schedule={
        # Every hour: auto-mark shipped orders as delivered after N days
        "auto-delivered": {
            "task": "app.tasks.tasks.auto_mark_delivered",
            "schedule": crontab(minute=0, hour="*"),
        },
        # Every hour: auto-complete delivered orders after N days
        "auto-complete": {
            "task": "app.tasks.tasks.auto_complete_orders",
            "schedule": crontab(minute=30, hour="*"),
        },
    },
)
