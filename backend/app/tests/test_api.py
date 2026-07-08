"""인증, 자녀, 추천 및 상세 API의 SQLite 회귀 테스트."""

from collections.abc import AsyncGenerator
from datetime import date, timedelta

import httpx
import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app import models  # noqa: F401 - 전체 metadata 등록
from app.core.database import get_session
from app.main import app
from app.models.service import LocalProgram, WelfareService
from app.models.user import User


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


async def override_session() -> AsyncGenerator[Session, None]:
    with Session(test_engine) as session:
        yield session


app.dependency_overrides[get_session] = override_session


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def client() -> AsyncGenerator[httpx.AsyncClient, None]:
    SQLModel.metadata.drop_all(test_engine)
    SQLModel.metadata.create_all(test_engine)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as api:
        yield api


def signup_payload(email: str = "parent@example.com") -> dict:
    return {
        "email": email,
        "password": "test-password",
        "display_name": "보호자",
        "child": {
            "nickname": "첫째",
            "birth_date": "2024-03-12",
            "region": "횡성군",
            "household_conditions": ["multi_child", "dual_income"],
        },
    }


async def signup_and_login(
    client: httpx.AsyncClient,
    email: str = "parent@example.com",
) -> tuple[dict[str, str], dict]:
    signup_response = await client.post("/auth/signup", json=signup_payload(email))
    assert signup_response.status_code == 201
    login_response = await client.post(
        "/auth/login",
        json={"email": email, "password": "test-password"},
    )
    assert login_response.status_code == 200
    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    me_response = await client.get("/me", headers=headers)
    assert me_response.status_code == 200
    return headers, me_response.json()["children"][0]


def test_app_main_import() -> None:
    from app.main import app as imported_app

    assert imported_app is app


def test_all_domain_tables_are_registered() -> None:
    assert set(SQLModel.metadata.tables) == {
        "users",
        "user_sessions",
        "children",
        "user_condition_profiles",
        "welfare_services",
        "local_programs",
        "service_match_results",
    }


@pytest.mark.anyio
async def test_age_preview_display(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/children/age-preview",
        json={"birth_date": "2024-03-12", "base_date": "2025-06-17"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "birth_date": "2024-03-12",
        "age_days": 462,
        "age_months": 15,
        "age_years": 1,
        "display_text": "생후 15개월 / D+462일",
    }


@pytest.mark.anyio
async def test_signup_and_me(client: httpx.AsyncClient) -> None:
    signup_response = await client.post("/auth/signup", json=signup_payload())
    assert signup_response.status_code == 201
    assert signup_response.json() == {
        "user_id": 1,
        "child_id": 1,
        "email": "parent@example.com",
        "display_name": "보호자",
    }
    assert "password_hash" not in signup_response.json()

    with Session(test_engine) as session:
        user = session.get(User, 1)
        assert user is not None
        assert user.password_hash != "test-password"
        assert user.password_hash.startswith("pbkdf2_sha256$")

    login_response = await client.post(
        "/auth/login",
        json={"email": "parent@example.com", "password": "test-password"},
    )
    token = login_response.json()["access_token"]
    me_response = await client.get(
        "/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "parent@example.com"
    assert len(me_response.json()["children"]) == 1


@pytest.mark.anyio
async def test_signup_schema_validation(client: httpx.AsyncClient) -> None:
    payload = signup_payload("invalid-email")
    payload["password"] = "short"
    response = await client.post("/auth/signup", json=payload)
    assert response.status_code == 422


@pytest.mark.anyio
async def test_household_conditions_validation(client: httpx.AsyncClient) -> None:
    payload = signup_payload()
    payload["child"]["household_conditions"] = ["verified_income_amount"]
    response = await client.post("/auth/signup", json=payload)
    assert response.status_code == 422


@pytest.mark.anyio
async def test_login_failure(client: httpx.AsyncClient) -> None:
    await client.post("/auth/signup", json=signup_payload())
    response = await client.post(
        "/auth/login",
        json={"email": "parent@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


@pytest.mark.anyio
async def test_logout_invalidates_token(client: httpx.AsyncClient) -> None:
    headers, _ = await signup_and_login(client)
    response = await client.post("/auth/logout", headers=headers)
    assert response.status_code == 200
    assert (await client.get("/me", headers=headers)).status_code == 401


@pytest.mark.anyio
async def test_children_require_ownership(client: httpx.AsyncClient) -> None:
    first_headers, first_child = await signup_and_login(client, "first@example.com")
    second_headers, _ = await signup_and_login(client, "second@example.com")

    own_response = await client.get(
        f"/children/{first_child['id']}",
        headers=first_headers,
    )
    other_response = await client.get(
        f"/children/{first_child['id']}",
        headers=second_headers,
    )
    assert own_response.status_code == 200
    assert other_response.status_code == 404


@pytest.mark.anyio
async def test_create_child_and_update_profile(client: httpx.AsyncClient) -> None:
    headers, _ = await signup_and_login(client)
    created = await client.post(
        "/children",
        headers=headers,
        json={
            "nickname": "둘째",
            "birth_date": "2025-01-01",
            "region": "횡성군",
            "household_conditions": ["multi_child"],
        },
    )
    assert created.status_code == 201
    child_id = created.json()["id"]
    updated = await client.put(
        f"/children/{child_id}/condition-profile",
        headers=headers,
        json={"household_conditions": ["multi_child", "single_parent"]},
    )
    assert updated.status_code == 200
    assert updated.json()["household_conditions"] == ["multi_child", "single_parent"]


def add_recommendation_samples() -> tuple[int, int]:
    today = date.today()
    with Session(test_engine) as session:
        welfare = WelfareService(
            source_id="test-open",
            title="승인된 신청 가능 복지",
            provider="PoC 샘플",
            category="복지서비스",
            region="전국",
            min_age_months=0,
            max_age_months=240,
            household_conditions=["다자녀"],
            application_start=today - timedelta(days=1),
            application_end=today + timedelta(days=30),
            description="PoC 상세 내용",
            target_description="0~240개월 자녀 가구",
            official_url="https://example.com/poc/test-open",
            contact_phone="033-000-0000",
            review_status="approved",
            is_active=True,
        )
        local = LocalProgram(
            source_id="test-upcoming",
            title="승인된 신청 예정 프로그램",
            provider="PoC 샘플",
            category="지역프로그램",
            region="횡성군",
            min_age_months=0,
            max_age_months=240,
            household_conditions=[],
            application_start=today + timedelta(days=10),
            application_end=today + timedelta(days=20),
            description="PoC 프로그램 상세",
            review_status="approved",
            is_active=True,
        )
        session.add(welfare)
        session.add(local)
        session.commit()
        session.refresh(welfare)
        session.refresh(local)
        return welfare.id, local.id


@pytest.mark.anyio
async def test_recommendations_response_shape(client: httpx.AsyncClient) -> None:
    headers, child = await signup_and_login(client)
    add_recommendation_samples()
    response = await client.get(
        f"/children/{child['id']}/recommendations",
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert {
        "id",
        "nickname",
        "birth_date",
        "region",
        "age_days",
        "age_months",
        "age_years",
        "display_text",
    } == body["child"].keys()
    assert {item["item_type"] for item in body["items"]} == {
        "welfare",
        "local_program",
    }
    assert all("summary" in item for item in body["items"])


@pytest.mark.anyio
async def test_service_detail_response_shape(client: httpx.AsyncClient) -> None:
    welfare_id, _ = add_recommendation_samples()
    response = await client.get(f"/recommendation-items/welfare/{welfare_id}")
    assert response.status_code == 200
    assert {
        "item_type",
        "id",
        "title",
        "description",
        "provider",
        "region",
        "min_age_months",
        "max_age_months",
        "target_description",
        "household_conditions",
        "application_status",
        "application_start",
        "application_end",
        "official_url",
        "contact_phone",
        "review_status",
        "is_active",
    } == response.json().keys()
