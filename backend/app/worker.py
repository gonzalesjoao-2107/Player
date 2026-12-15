from celery import Celery

from app.config import get_settings

celery_app = Celery("moderniza", broker=get_settings().redis_url, backend=get_settings().redis_url)


@celery_app.task(name="moderniza.ping")
def ping() -> str:
    return "pong"
