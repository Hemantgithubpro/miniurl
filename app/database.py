from __future__ import annotations

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def _get_db_url() -> str:
    db_path = os.getenv("MINIURL_DB_PATH", "./miniurl.db")
    # SQLite file path
    return f"sqlite:///{db_path}"


engine = create_engine(
    _get_db_url(),
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
