from sqlalchemy import event

from app.core.database import make_session_factory
from app.masha.models import Base


def create_session_factory(
    url="sqlite:///./masha_metrics.db", **kwargs
):
    factory = make_session_factory(url, **kwargs)
    engine = factory.kw["bind"]

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return factory


SessionLocal = create_session_factory()


def init_db(factory=SessionLocal):
    Base.metadata.create_all(factory.kw["bind"])