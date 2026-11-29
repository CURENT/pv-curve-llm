"""
One-off: copy rows from a SQLite file into DATABASE_URL (Postgres).

Usage (from repo root pv-curve-llm):
  DATABASE_URL=postgresql+psycopg2://pv:pv@localhost:5432/pvcurve \\
    python -m web.backend.scripts.migrate_sqlite_to_postgres web_app.db
"""
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from web.backend.database.database import Base
from web.backend.database.models import (
    UserSession,
    User,
    Conversation,
    Message,
    PVCurve,
)

# Parents first, then children (FK order)
TABLES = [UserSession, User, Conversation, Message, PVCurve]


def copy_all(src_url: str, dest_url: str) -> dict[str, int]:
    """Copy all app tables from src → dest. Skip rows whose PK already exists."""
    src_engine = create_engine(src_url)
    dest_engine = create_engine(dest_url)

    Base.metadata.create_all(bind=dest_engine)

    SrcSession = sessionmaker(bind=src_engine)
    DestSession = sessionmaker(bind=dest_engine)
    src = SrcSession()
    dest = DestSession()
    counts: dict[str, int] = {}

    try:
        for model in TABLES:
            copied = 0
            pk_col = list(model.__table__.primary_key.columns)[0]
            for row in src.query(model).all():
                pk_val = getattr(row, pk_col.name)
                exists = dest.query(model).filter(pk_col == pk_val).first()
                if exists:
                    continue
                dest.merge(row)  # copy detached row into dest session
                copied += 1
            dest.commit()
            counts[model.__tablename__] = copied
    finally:
        src.close()
        dest.close()
        src_engine.dispose()
        dest_engine.dispose()

    return counts


def main() -> None:
    sqlite_path = sys.argv[1] if len(sys.argv) > 1 else "web_app.db"
    dest_url = os.environ.get("DATABASE_URL")
    if not dest_url:
        raise SystemExit("Set DATABASE_URL to the Postgres connection string")

    src_url = f"sqlite:///{sqlite_path}"
    counts = copy_all(src_url, dest_url)
    for table, n in counts.items():
        print(f"{table}: copied {n} rows")


if __name__ == "__main__":
    main()