from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.db import SessionLocal
from app.identity.router import router as identity_router
from app.identity.seed import seed_users
from app.configuration.router import router as configuration_router
from app.discovery.router import router as discovery_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    spec = get_settings().seed_users
    if spec:
        with SessionLocal() as db:
            seed_users(db, spec)
    yield


app = FastAPI(title="Moderniza.AI", lifespan=lifespan)
app.include_router(identity_router)
app.include_router(configuration_router)
app.include_router(discovery_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
