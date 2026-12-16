from collections.abc import Generator

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings
from fastapi import Request

settings = get_settings()

SCHEMA = "clinica_veterinaria"

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    hide_parameters=True,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def get_db(request: Request) -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        try:
            db.info["sucursal_id"] = max(1, int(request.headers.get("X-Sucursal-ID", "1")))
        except ValueError:
            db.info["sucursal_id"] = 1
        yield db
    finally:
        db.close()
