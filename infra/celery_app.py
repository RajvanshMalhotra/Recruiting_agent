# # Celery application

# from celery import Celery

# celery_app = Celery(
#     "recruiter_agent",
#     broker="redis://localhost:6379/0",
#     backend="redis://localhost:6379/1"
# )


# infra/celery_app.py

from celery import Celery
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "recruiter_agent",
    broker="redis://localhost:6379/0",  # make sure port matches Redis
    backend="redis://localhost:6379/1",
    include=["api.tasks"]
)

celery_app.autodiscover_tasks(["api"])

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
)
