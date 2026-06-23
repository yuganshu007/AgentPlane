import os

from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

load_dotenv()

DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/agentplane"
engine = None


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)


def get_engine():
    global engine
    if engine is None:
        connect_args = {}
        engine_args = {}
        database_url = get_database_url()
        if database_url.startswith("sqlite"):
            connect_args = {"check_same_thread": False}
            if database_url == "sqlite:///:memory:":
                engine_args["poolclass"] = StaticPool
        engine = create_engine(database_url, echo=False, connect_args=connect_args, **engine_args)
    return engine


def reset_engine() -> None:
    global engine
    if engine is not None:
        engine.dispose()
    engine = None


def init_db() -> None:
    import models  # noqa: F401

    SQLModel.metadata.create_all(get_engine())


def get_session() -> Session:
    return Session(get_engine())


def check_database() -> bool:
    with get_session() as session:
        session.exec(text("SELECT 1"))
    return True


if __name__ == "__main__":
    init_db()
    print("Database initialized")
