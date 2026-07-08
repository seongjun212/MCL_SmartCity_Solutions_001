"""RUN_POSTGRES_TESTS=1일 때만 실행하는 실제 PostgreSQL API 통합 테스트."""

import os
import secrets
from datetime import UTC, datetime

import httpx
import pytest
from sqlmodel import Session, delete, select

from app.core.database import engine, get_session
from app.main import app
from app.models.child import Child, UserConditionProfile
from app.models.service import ServiceMatchResult
from app.models.user import User, UserSession


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_TESTS") != "1",
    reason="RUN_POSTGRES_TESTS=1인 명시적 실제 PostgreSQL 테스트에서만 실행",
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_postgres_signup_login_recommendation_detail_flow() -> None:
    unique = datetime.now(UTC).strftime("%Y%m%d%H%M%S%f") + secrets.token_hex(2)
    email = f"postgres-test+{unique}@example.com"
    previous_override = app.dependency_overrides.pop(get_session, None)
    token: str | None = None
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            signup = await client.post(
                "/auth/signup",
                json={
                    "email": email,
                    "password": "postgres-test-password",
                    "display_name": "PostgreSQL 테스트",
                    "child": {
                        "nickname": f"PG-{unique[-8:]}",
                        "birth_date": "2024-03-12",
                        "region": "횡성군",
                        "household_conditions": ["multi_child"],
                    },
                },
            )
            assert signup.status_code == 201, signup.text
            child_id = signup.json()["child_id"]
            login = await client.post(
                "/auth/login",
                json={"email": email, "password": "postgres-test-password"},
            )
            assert login.status_code == 200, login.text
            token = login.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            me = await client.get("/me", headers=headers)
            assert me.status_code == 200, me.text
            assert child_id in {child["id"] for child in me.json()["children"]}
            recommendations = await client.get(
                f"/children/{child_id}/recommendations",
                headers=headers,
            )
            assert recommendations.status_code == 200, recommendations.text
            assert {"child", "items"} == recommendations.json().keys()
            assert recommendations.json()["items"], "seed-services 실행 및 승인 상태 확인 필요"
            first = recommendations.json()["items"][0]
            detail = await client.get(
                f"/recommendation-items/{first['item_type']}/{first['id']}"
            )
            assert detail.status_code == 200, detail.text
            assert {"item_type", "id", "title", "description"} <= detail.json().keys()
            logout = await client.post("/auth/logout", headers=headers)
            assert logout.status_code == 200, logout.text
    finally:
        if previous_override is not None:
            app.dependency_overrides[get_session] = previous_override
        with Session(engine) as session:
            user = session.exec(select(User).where(User.email == email)).first()
            if user is not None:
                child_ids = list(
                    session.exec(select(Child.id).where(Child.user_id == user.id)).all()
                )
                if child_ids:
                    session.exec(
                        delete(ServiceMatchResult).where(
                            ServiceMatchResult.child_id.in_(child_ids)
                        )
                    )
                    session.exec(
                        delete(UserConditionProfile).where(
                            UserConditionProfile.child_id.in_(child_ids)
                        )
                    )
                    session.exec(delete(Child).where(Child.id.in_(child_ids)))
                session.exec(delete(UserSession).where(UserSession.user_id == user.id))
                session.delete(user)
                session.commit()
