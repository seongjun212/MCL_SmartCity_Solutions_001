"""SQLModel 데이터베이스 연결과 세션 의존성."""

from collections.abc import Generator

from sqlmodel import Session, create_engine

from app.core.config import settings


engine = create_engine(settings.database_url, pool_pre_ping=True)


def get_session() -> Generator[Session, None, None]:
    """요청 단위 데이터베이스 세션을 제공합니다."""

    with Session(engine) as session:
        yield session
