"""Общая инфраструктура БД: фабрика сессий.

Декларативная база (`Base`) намеренно объявлена в каждом пакете отдельно:
пакеты `app/yanzhima` и `app/lera` — независимые реализации одного варианта
и описывают одни и те же таблицы, поэтому им нужны раздельные `MetaData`.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def make_session_factory(url: str = "sqlite:///./metrics.db", **kwargs) -> sessionmaker:
    engine = create_engine(url, **kwargs)
    return sessionmaker(bind=engine, expire_on_commit=False)
