from alembic import context

from ledgerlens.repository.db import engine
from ledgerlens.repository.models import Base

with engine().connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
