from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine

from app.core.config import settings

engine: Engine = create_engine(
    settings.database_url,
    pool_pre_ping=settings.mysql_pool_pre_ping,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db_session() -> Session:
    return SessionLocal()


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def check_database_connection(*, raise_on_error: bool = False) -> tuple[bool, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "database connected"
    except Exception as exc:
        if raise_on_error:
            raise
        return False, f"database unavailable: {exc.__class__.__name__}"
