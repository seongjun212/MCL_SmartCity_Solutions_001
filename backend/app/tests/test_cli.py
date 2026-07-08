"""내부 운영 CLI와 seed 서비스의 최소 회귀 테스트."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select
from typer.testing import CliRunner

import app.cli.commands as cli_commands
from app.cli.commands import cli
from app.models.service import LocalProgram, WelfareService
from app.models.child import Child, UserConditionProfile
from app.models.user import User, UserSession
from app.services.sample_service import load_sample_services
from app.services.service_admin import (
    seed_services,
    set_review_status,
    set_service_active,
)


def make_test_engine():
    return create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def test_sample_services_json_loads_and_covers_poc_cases() -> None:
    services = load_sample_services()

    assert len(services) >= 6
    assert {service.category for service in services} == {
        "복지서비스",
        "지역프로그램",
    }
    assert any(service.region == "전국" for service in services)
    assert any(service.region == "강원특별자치도" for service in services)
    assert any("횡성" in service.region for service in services)
    assert all(
        "샘플" in f"{service.title} {service.provider} {service.description}"
        or "PoC" in f"{service.title} {service.provider} {service.description}"
        for service in services
    )
    poc_date = date(2026, 7, 6)
    assert any(
        service.application_start <= poc_date <= service.application_end
        for service in services
    )
    assert any(
        poc_date <= service.application_end <= poc_date + timedelta(days=3)
        for service in services
    )
    assert any(service.application_start > poc_date for service in services)


def test_seed_services_prevents_duplicates() -> None:
    test_engine = make_test_engine()
    SQLModel.metadata.create_all(test_engine)

    with Session(test_engine) as session:
        first_inserted = seed_services(session)
        second_inserted = seed_services(session)
        welfare_count = len(session.exec(select(WelfareService)).all())
        local_count = len(session.exec(select(LocalProgram)).all())

    assert first_inserted == len(load_sample_services())
    assert second_inserted == 0
    assert welfare_count + local_count == len(load_sample_services())


def test_admin_updates_are_scoped_by_item_type() -> None:
    test_engine = make_test_engine()
    SQLModel.metadata.create_all(test_engine)

    with Session(test_engine) as session:
        seed_services(session)
        welfare = session.exec(select(WelfareService)).first()
        local = session.exec(select(LocalProgram)).first()
        assert welfare is not None
        assert local is not None

        approved = set_review_status(session, "welfare", welfare.id, "approved")
        closed = set_service_active(session, "local_program", local.id, False)

        assert approved is not None
        assert approved.review_status == "approved"
        assert closed is not None
        assert closed.is_active is False
        assert session.get(LocalProgram, local.id).review_status == "pending"
        assert session.get(WelfareService, welfare.id).is_active is True


def test_approve_and_close_cli_update_selected_tables(monkeypatch) -> None:
    test_engine = make_test_engine()
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        seed_services(session)
        welfare_id = session.exec(select(WelfareService.id)).first()
        local_id = session.exec(select(LocalProgram.id)).first()

    monkeypatch.setattr(cli_commands, "engine", test_engine)
    runner = CliRunner()
    approved = runner.invoke(
        cli,
        ["approve-service", "--item-type", "welfare", "--item-id", str(welfare_id)],
    )
    closed = runner.invoke(
        cli,
        ["close-service", "--item-type", "local_program", "--item-id", str(local_id)],
    )

    assert approved.exit_code == 0
    assert ": approved" in approved.output
    assert closed.exit_code == 0
    assert "is_active=false" in closed.output


@pytest.mark.parametrize("command", ["approve-service", "close-service"])
def test_item_type_rejects_unknown_value(command: str) -> None:
    result = CliRunner().invoke(
        cli,
        [command, "--item-type", "unknown", "--item-id", "1"],
    )

    assert result.exit_code == 2
    assert "Invalid value" in result.output


def test_run_matching_is_placeholder() -> None:
    result = CliRunner().invoke(cli, ["run-matching", "--child-id", "1"])

    assert result.exit_code == 0
    assert "matching logic is not implemented yet" in result.output


def test_orphan_child_cli_lists_and_assigns(monkeypatch) -> None:
    test_engine = make_test_engine()
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        user = User(
            email="owner@example.com",
            password_hash="test-only",
            display_name="테스트 사용자",
        )
        child = Child(nickname="기존 자녀", birth_date=date(2024, 1, 1))
        session.add(user)
        session.add(child)
        session.commit()
        session.refresh(user)
        session.refresh(child)
        user_id = user.id
        child_id = child.id

    monkeypatch.setattr(cli_commands, "engine", test_engine)
    runner = CliRunner()
    listed = runner.invoke(cli, ["list-orphan-children"])
    assigned = runner.invoke(
        cli,
        [
            "assign-child-owner",
            "--child-id",
            str(child_id),
            "--user-id",
            str(user_id),
        ],
    )
    listed_after = runner.invoke(cli, ["list-orphan-children"])

    assert listed.exit_code == 0
    assert "기존 자녀" in listed.output
    assert assigned.exit_code == 0
    assert f"user_id={user_id}" in assigned.output
    assert "Orphan children: 0" in listed_after.output


def test_smoke_cleanup_cli_only_deletes_smoke_account(monkeypatch) -> None:
    test_engine = make_test_engine()
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        smoke_user = User(
            email="smoke+unit@example.com",
            password_hash="test-only",
            display_name="Smoke Test Parent",
        )
        normal_user = User(
            email="parent@example.com",
            password_hash="test-only",
            display_name="일반 사용자",
        )
        session.add(smoke_user)
        session.add(normal_user)
        session.flush()
        child = Child(
            user_id=smoke_user.id,
            nickname="Smoke Test Child",
            birth_date=date(2024, 1, 1),
        )
        session.add(child)
        session.flush()
        session.add(
            UserConditionProfile(child_id=child.id, household_conditions=[])
        )
        session.add(
            UserSession(
                user_id=smoke_user.id,
                access_token="smoke-unit-token",
                expires_at=datetime.now(UTC) + timedelta(days=1),
            )
        )
        session.commit()

    monkeypatch.setattr(cli_commands, "engine", test_engine)
    runner = CliRunner()
    listed = runner.invoke(cli, ["list-smoke-users"])
    rejected = runner.invoke(
        cli,
        ["cleanup-smoke-user", "--email", "parent@example.com"],
    )
    cleaned = runner.invoke(
        cli,
        ["cleanup-smoke-user", "--email", "smoke+unit@example.com"],
    )

    assert listed.exit_code == 0
    assert "smoke+unit@example.com" in listed.output
    assert "parent@example.com" not in listed.output
    assert rejected.exit_code == 1
    assert "smoke+" in rejected.output
    assert cleaned.exit_code == 0
    with Session(test_engine) as session:
        assert session.exec(
            select(User).where(User.email == "smoke+unit@example.com")
        ).first() is None
        assert session.exec(
            select(User).where(User.email == "parent@example.com")
        ).first() is not None
