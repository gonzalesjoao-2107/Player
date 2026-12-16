import os

# A suíte recria as tabelas a cada teste. Nunca apontar para o banco do ambiente.
os.environ["MODERNIZA_DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["MODERNIZA_SEED_USERS"] = ""
os.environ["MODERNIZA_COOKIE_SECURE"] = "false"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db import Base, engine, get_db
from app.identity import models  # noqa: F401
from app.discovery import models as discovery_models  # noqa: F401
from app.identity.seed import seed_users
from app.main import app

SEED = "ana:tech_lead:s1;beto:architect:s2;caio:manager:s3"


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as db:
        seed_users(db, SEED)

    def _db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = _db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
