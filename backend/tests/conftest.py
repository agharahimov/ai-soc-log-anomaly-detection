import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import get_db
from app import main


@pytest.fixture
def database(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    main.Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db(database):
    with sessionmaker(bind=database, autoflush=False)() as session:
        yield session


@pytest.fixture
def client(database, monkeypatch):
    def isolated_db():
        with sessionmaker(bind=database, autoflush=False)() as session:
            yield session

    monkeypatch.setattr(main, "engine", database)
    main.app.dependency_overrides[get_db] = isolated_db
    try:
        with TestClient(main.app, base_url="http://localhost") as client:
            yield client
    finally:
        main.app.dependency_overrides.clear()
