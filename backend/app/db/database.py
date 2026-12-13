import os

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("SOC_DATABASE_URL", "sqlite:///./soc_mvp.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False, "timeout": 10})
SessionLocal = sessionmaker(autoflush=False, bind=engine)
Base = declarative_base()


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")


def begin_write(db):
    # SQLite serializes the lookup and insert, including across worker processes.
    db.execute(text("BEGIN IMMEDIATE"))


def get_db():
    with SessionLocal() as db:
        yield db
