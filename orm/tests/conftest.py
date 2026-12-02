import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_db
from app.core.oauth2 import get_current_user
from app.db import models


@pytest.fixture
def client():
    db = next(get_db())

    test_user = db.query(models.User).first()

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: test_user

    yield TestClient(app)

    app.dependency_overrides.clear()
    db.close()