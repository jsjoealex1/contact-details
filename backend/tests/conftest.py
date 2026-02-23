"""Pytest fixtures: DB session, test client."""
import os
import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("DEFAULT_COUNTRY", "GB")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token")

from app.db.base import Base
from app.db.models import Person
from app.main import app


# SQLite for fast tests; use Postgres URL for integration tests if needed
SQLITE_URL = "sqlite:///./test.db"


@pytest.fixture(scope="function")
def db_engine():
    engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(db_engine) -> Generator[Session, None, None]:
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_engine):
    from app.db import session
    session.engine = db_engine
    session.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    with TestClient(app) as c:
        yield c
