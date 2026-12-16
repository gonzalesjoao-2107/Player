from celery import Celery

from app.config import get_settings

celery_app = Celery("moderniza", broker=get_settings().redis_url, backend=get_settings().redis_url)


@celery_app.task(name="moderniza.ping")
def ping() -> str:
    return "pong"


@celery_app.task(name="moderniza.discovery.run")
def run_discovery_task(project_id: int, discovery_id: int) -> None:
    from app.db import SessionLocal
    from app.discovery.router import get_store, source_dir
    from app.discovery.runner import run_discovery

    with SessionLocal() as db:
        run_discovery(db, project_id, discovery_id, get_store(), source_dir(project_id))
