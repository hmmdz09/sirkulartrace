import os
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "sirkulartrace.db"

Base = declarative_base()


def get_database_url() -> str:
    env_url = (os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or "").strip()
    if env_url:
        if env_url.startswith("postgres://"):
            return "postgresql+psycopg://" + env_url[len("postgres://") :]
        if env_url.startswith("postgresql://"):
            return "postgresql+psycopg://" + env_url[len("postgresql://") :]
        return env_url

    custom_path = os.environ.get("SIRKULARTRACE_DB_PATH")
    if custom_path:
        db_path = Path(custom_path)
    elif os.environ.get("VERCEL"):
        # Vercel function root is read-only; /tmp is writable when no Postgres URL is configured.
        db_path = Path("/tmp/sirkulartrace.db")
    else:
        db_path = DEFAULT_DB_PATH

    db_path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{db_path.as_posix()}"


def build_engine(db_url: str | None = None):
    url = db_url or get_database_url()
    is_sqlite = url.startswith("sqlite")
    engine_kwargs: dict = {"pool_pre_ping": True}
    if is_sqlite:
        engine_kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    else:
        engine_kwargs["pool_size"] = 10
        engine_kwargs["max_overflow"] = 20
        engine_kwargs["pool_recycle"] = 300

    eng = create_engine(url, **engine_kwargs)

    if is_sqlite:

        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            # WAL + busy_timeout prevent SQLITE_BUSY under 100-request concurrency benchmarks.
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA busy_timeout=30000;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

    return eng


engine = build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def reset_engine(db_url: str | None = None) -> None:
    """Rebind global engine and sessionmaker for isolated test databases."""
    global engine, SessionLocal
    engine.dispose()
    engine = build_engine(db_url)
    SessionLocal.configure(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
