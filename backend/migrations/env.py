from alembic import context

from app.db import Base, engine
from app.identity import models  # noqa: F401
from app.configuration import models as configuration_models  # noqa: F401
from app.discovery import models as discovery_models  # noqa: F401

with engine.connect() as conn:
    context.configure(connection=conn, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
    conn.commit()
