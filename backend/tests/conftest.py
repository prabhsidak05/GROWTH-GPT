from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.db.engine import configure_engine, get_session_factory, init_db
from app.db.seed import seed_demo_data
from app.main import app


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_growthgpt.db"
    engine = configure_engine(f"sqlite:///{db_file}", backend_hint="sqlite")
    init_db(engine)

    session_factory = get_session_factory()
    db = session_factory()
    try:
        seed_demo_data(db)
    finally:
        db.close()

    with TestClient(app) as test_client:
        yield test_client
