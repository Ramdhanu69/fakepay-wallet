from sqlalchemy import create_engine

from alembic import context
from app.config import Settings
from app.models import Base

# Tests pass their own URL; the command line uses DATABASE_URL.
url = context.config.attributes.get("url") or Settings().database_url

engine = create_engine(url)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
