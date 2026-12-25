"""Each run uses a fresh SQLite file. Set LQ_TEST_DATABASE_URL to run against PostgreSQL instead."""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="lq-test-")
os.environ["LQ_DATABASE_URL"] = os.environ.get("LQ_TEST_DATABASE_URL") or (
    "sqlite:///" + os.path.join(_TMP, "test.db").replace("\\", "/"))
os.environ["LQ_ENVIRONMENT"] = "test"
os.environ["LQ_LOGIN_RATE_LIMIT_PER_MINUTE"] = "1000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import Base, get_engine  # noqa: E402
from app.main import app  # noqa: E402
from helpers import register  # noqa: E402


@pytest.fixture(scope="session")
def client():
    Base.metadata.create_all(bind=get_engine())
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def parent_a(client):
    return register(client, "parent.a@example.test")


@pytest.fixture(scope="session")
def parent_b(client):
    return register(client, "parent.b@example.test")
