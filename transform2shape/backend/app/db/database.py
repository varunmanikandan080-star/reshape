from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

from app.config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    future=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from sqlalchemy import text
    from app.db import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            for table in Base.metadata.sorted_tables:
                conn.execute(
                    text(f'ALTER TABLE "{table.name}" ENABLE ROW LEVEL SECURITY')
                )
    if settings.DATABASE_URL.startswith("sqlite"):
        with engine.begin() as conn:
            migrations = {
                "generation_jobs": {
                    "image_ids": "TEXT",
                    "text_prompt": "TEXT",
                    "owner_id": "VARCHAR(64)",
                },
                "uploaded_images": {"owner_id": "VARCHAR(64)"},
                "generated_models": {"owner_id": "VARCHAR(64)"},
            }
            for table, columns in migrations.items():
                existing = {
                    row[1]
                    for row in conn.execute(text(f"PRAGMA table_info({table})"))
                }
                for column, column_type in columns.items():
                    if column not in existing:
                        conn.execute(
                            text(f"ALTER TABLE {table} ADD COLUMN {column} {column_type}")
                        )
