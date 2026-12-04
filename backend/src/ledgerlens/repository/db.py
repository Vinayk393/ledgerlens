import os

from sqlalchemy import create_engine

DEFAULT_URL = (
    "postgresql+psycopg://ledgerlens:local-ledgerlens-only@localhost:54329/ledgerlens"
)


def engine():
    return create_engine(
        os.environ.get("DATABASE_URL", DEFAULT_URL), pool_pre_ping=True
    )
