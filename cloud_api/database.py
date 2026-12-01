"""Database engine and session factory for the cloud API."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# e.g. postgresql://clouduser:<password>@postgres:5432/clouddb (set in .env)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cloud_api.db")

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
