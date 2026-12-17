"""D3b (Лера): интеграционные тесты на in-memory SQLite."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from app.core.database import make_session_factory
from app.lera import api
from app.lera.models import Base
from app.lera.uow import UnitOfWork


@pytest.fixture
def session_factory():
    factory = make_session_factory(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(factory.kw["bind"])
    yield factory
    Base.metadata.drop_all(factory.kw["bind"])


@pytest.fixture
def uow_factory(session_factory):
    return lambda: UnitOfWork(session_factory)


@pytest.fixture
def client(uow_factory):
    app = api.create_app()
    app.dependency_overrides[api.get_uow_factory] = lambda: uow_factory
    return TestClient(app)
