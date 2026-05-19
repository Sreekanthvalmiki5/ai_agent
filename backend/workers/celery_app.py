from celery import Celery
import os

celery_app = Celery(
    "job_agent",
     broker="redis://localhost:6379/0",

    backend="redis://localhost:6379/1",

    include=[
        "workers.scrape_task",
        "workers.match_task",
    ]
)

celery_app.conf.update(
    task_serializer="json",
    result_expires=3600,
    worker_concurrency=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_routes={
        "workers.scrape_task.scrape_linkedin_task": {"queue": "crawlers"},
        "workers.scrape_task.scrape_naukri_task":   {"queue": "crawlers"},
        "workers.scrape_task.scrape_company_task":  {"queue": "crawlers"},
        "workers.match_task.match_and_apply_task":  {"queue": "matchers"},
    }
)
