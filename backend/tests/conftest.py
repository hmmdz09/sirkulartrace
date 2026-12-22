"""Isolated SQLite database and ASGI HTTP client fixtures for pytest."""

import os
from pathlib import Path
import pytest
import pytest_asyncio
import httpx
import app.database as db_module
from app.main import app, initialize_system


@pytest.fixture(scope="function")
def isolated_db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    test_db = tmp_path / "test_sirkulartrace.db"
    monkeypatch.setenv("SIRKULARTRACE_DB_PATH", str(test_db))
    db_module.reset_engine(f"sqlite:///{test_db.as_posix()}")
    initialize_system(seed=True)
    yield test_db
    db_module.engine.dispose()
    os.environ.pop("SIRKULARTRACE_DB_PATH", None)


@pytest_asyncio.fixture
async def async_client(isolated_db_path: Path):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
