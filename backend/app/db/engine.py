from typing import Any, Dict, Generator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.base import Base


def normalize_database_url(raw_url: str, backend_hint: str = "") -> str:
    """
    Normalize connection URLs across PostgreSQL, MySQL, Supabase, and SQLite.

    Supports interchangeable backends:
    - supabase:// or postgres:// -> postgresql+psycopg://
    - postgresql:// -> postgresql+psycopg://
    - mysql:// -> mysql+pymysql://
    - sqlite:/// -> sqlite:///
    """
    url = raw_url.strip()
    hint = backend_hint.strip().lower()

    if url.startswith("supabase://"):
        url = "postgresql+psycopg://" + url[len("supabase://"):]
    elif url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    elif url.startswith("mysql://"):
        url = "mysql+pymysql://" + url[len("mysql://"):]

    if hint == "supabase" and url.startswith("postgresql+psycopg://") and "sslmode=" not in url:
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}sslmode=require"

    return url


def build_engine(database_url: str | None = None, backend_hint: str | None = None, echo: bool | None = None) -> Engine:
    settings = get_settings()
    raw_url = database_url or settings.DATABASE_URL
    hint = backend_hint if backend_hint is not None else settings.DB_BACKEND
    normalized_url = normalize_database_url(raw_url, hint)
    use_echo = settings.DB_ECHO if echo is None else echo

    connect_args: Dict[str, Any] = {}
    engine_kwargs: Dict[str, Any] = {"echo": use_echo, "future": True}

    if normalized_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    else:
        engine_kwargs.update(
            {
                "pool_pre_ping": True,
                "pool_size": 10,
                "max_overflow": 20,
                "pool_recycle": 1800,
            }
        )

    return create_engine(normalized_url, connect_args=connect_args, **engine_kwargs)


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = build_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine(), expire_on_commit=False)
    return _SessionLocal


def configure_engine(database_url: str, backend_hint: str = "") -> Engine:
    """Reconfigure global engine (useful for tests and runtime dialect switching)."""
    global _engine, _SessionLocal
    _engine = build_engine(database_url=database_url, backend_hint=backend_hint)
    _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine, expire_on_commit=False)
    return _engine


def init_db(target_engine: Engine | None = None) -> None:
    engine = target_engine or get_engine()
    import app.db.models  # noqa: F401
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def detect_dialect_info(db: Session | None = None) -> Dict[str, Any]:
    settings = get_settings()
    engine = get_engine()
    dialect_name = engine.dialect.name
    healthy = True
    try:
        if db is not None:
            db.execute(text("SELECT 1"))
        else:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
    except Exception:
        healthy = False

    backend_label = settings.DB_BACKEND.lower()
    if backend_label == "sqlite" and dialect_name != "sqlite":
        backend_label = dialect_name

    return {
        "configured_backend": backend_label,
        "sqlalchemy_dialect": dialect_name,
        "driver": engine.dialect.driver,
        "supported_backends": ["postgresql", "mysql", "supabase", "sqlite"],
        "supabase_sdk_configured": bool(settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY),
        "healthy": healthy,
    }
