from celery import Celery
import os

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://redis:6379/0"
)

celery_app = Celery(
    "edxso",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["tasks"]
)

celery_app.conf.update(
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True
)
