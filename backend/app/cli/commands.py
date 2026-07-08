"""개발자·내부 운영 담당자를 위한 최소 관리 CLI."""

from enum import Enum

import typer
from sqlalchemy import text
from sqlmodel import Session, select

from app.core.database import engine
from app.models.service import LocalProgram, WelfareService
from app.services.children import assign_child_owner, list_orphan_children
from app.services.smoke_cleanup import (
    SMOKE_EMAIL_PREFIX,
    cleanup_smoke_user,
    list_smoke_users,
)
from app.services.service_admin import seed_services as seed_service_records
from app.services.service_admin import set_review_status, set_service_active


cli = typer.Typer(help="아이키움 내부 운영 CLI")


class ItemType(str, Enum):
    """CLI에서 지원하는 운영 항목 유형."""

    welfare = "welfare"
    local_program = "local_program"


@cli.command("db-health")
def db_health() -> None:
    """DATABASE_URL의 DB 연결 상태를 확인합니다."""

    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar_one()
    except Exception as error:
        typer.echo(f"DB health check failed: {error}", err=True)
        raise typer.Exit(code=1) from error
    typer.echo(f"SELECT 1: {result}")
    typer.echo("DB health check succeeded")


@cli.command("seed-services")
def seed_services_command() -> None:
    """샘플 JSON 데이터를 DB에 중복 없이 적재합니다."""

    with Session(engine) as session:
        inserted = seed_service_records(session)
    typer.echo(f"샘플 서비스 {inserted}건 적재 완료")


@cli.command("list-services")
def list_services() -> None:
    """복지서비스와 지역 프로그램을 간단한 목록으로 출력합니다."""

    with Session(engine) as session:
        services = [
            *session.exec(select(WelfareService).order_by(WelfareService.id)).all(),
            *session.exec(select(LocalProgram).order_by(LocalProgram.id)).all(),
        ]
    if not services:
        typer.echo("등록된 서비스가 없습니다.")
        return
    typer.echo(
        "item_type\tid\tsource_id\ttitle\tprovider\treview_status\t"
        "is_active\tapplication_start\tapplication_end"
    )
    typed_services = [
        *((ItemType.welfare.value, service) for service in services if isinstance(service, WelfareService)),
        *((ItemType.local_program.value, service) for service in services if isinstance(service, LocalProgram)),
    ]
    for item_type, service in typed_services:
        typer.echo(
            f"{item_type}\t{service.id}\t{service.source_id}\t{service.title}\t"
            f"{service.provider}\t{service.review_status}\t{service.is_active}\t"
            f"{service.application_start}\t{service.application_end}"
        )


@cli.command("approve-service")
def approve_service(
    item_type: ItemType = typer.Option(..., help="welfare 또는 local_program"),
    item_id: int = typer.Option(..., min=1),
) -> None:
    """특정 서비스의 검수 상태를 approved로 변경합니다."""

    with Session(engine) as session:
        service = set_review_status(session, item_type.value, item_id, "approved")
    if service is None:
        typer.echo(
            f"Service not found: item_type={item_type.value}, item_id={item_id}",
            err=True,
        )
        raise typer.Exit(code=1)
    typer.echo(f"{item_type.value} {service.id} {service.title}: approved")


@cli.command("close-service")
def close_service(
    item_type: ItemType = typer.Option(..., help="welfare 또는 local_program"),
    item_id: int = typer.Option(..., min=1),
) -> None:
    """특정 서비스의 활성 여부를 false로 변경합니다."""

    with Session(engine) as session:
        service = set_service_active(session, item_type.value, item_id, False)
    if service is None:
        typer.echo(
            f"Service not found: item_type={item_type.value}, item_id={item_id}",
            err=True,
        )
        raise typer.Exit(code=1)
    typer.echo(f"{item_type.value} {service.id} {service.title}: is_active=false")


@cli.command("run-matching")
def run_matching(child_id: int = typer.Option(..., min=1)) -> None:
    """향후 구현할 추천 매칭 명령의 placeholder입니다."""

    typer.echo(f"child_id={child_id}: matching logic is not implemented yet")


@cli.command("list-orphan-children")
def list_orphan_children_command() -> None:
    """PoC 인증 도입 전에 생성된 무소유 자녀를 출력합니다."""

    with Session(engine) as session:
        children = list_orphan_children(session)
    if not children:
        typer.echo("Orphan children: 0")
        return
    typer.echo("id\tnickname\tbirth_date\tregion\tcreated_at")
    for child in children:
        typer.echo(
            f"{child.id}\t{child.nickname}\t{child.birth_date}\t"
            f"{child.region or '-'}\t{child.created_at}"
        )


@cli.command("assign-child-owner")
def assign_child_owner_command(
    child_id: int = typer.Option(..., min=1),
    user_id: int = typer.Option(..., min=1),
) -> None:
    """PoC/개발 데이터의 무소유 자녀를 특정 사용자에게 연결합니다."""

    with Session(engine) as session:
        child, error = assign_child_owner(session, child_id, user_id)
    if error is not None:
        typer.echo(error, err=True)
        raise typer.Exit(code=1)
    typer.echo(f"Assigned child_id={child.id} to user_id={child.user_id}")


@cli.command("list-smoke-users")
def list_smoke_users_command() -> None:
    """PoC smoke+ 테스트 계정 목록을 출력합니다."""

    with Session(engine) as session:
        users = list_smoke_users(session)
    if not users:
        typer.echo("Smoke users: 0")
        return
    typer.echo("id\temail\tdisplay_name\tcreated_at\tis_active")
    for user in users:
        typer.echo(
            f"{user.id}\t{user.email}\t{user.display_name}\t"
            f"{user.created_at}\t{user.is_active}"
        )


@cli.command("cleanup-smoke-user")
def cleanup_smoke_user_command(
    email: str = typer.Option(..., help="smoke+로 시작하는 정확한 테스트 이메일"),
) -> None:
    """정확한 smoke+ 계정과 그 계정이 소유한 테스트 데이터만 삭제합니다."""

    try:
        with Session(engine) as session:
            result = cleanup_smoke_user(session, email)
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from error
    if result is None:
        typer.echo(f"Smoke user not found: email={email}", err=True)
        raise typer.Exit(code=1)
    typer.echo(
        f"Cleaned smoke user: email={result.email}, user_id={result.user_id}, "
        f"sessions={result.session_count}, children={result.child_count}, "
        f"profiles={result.profile_count}, matches={result.match_count}"
    )


@cli.command("cleanup-smoke-users")
def cleanup_smoke_users_command(
    email_prefix: str = typer.Option(SMOKE_EMAIL_PREFIX),
    yes: bool = typer.Option(False, "--yes", help="목록의 모든 smoke 계정 삭제 확인"),
) -> None:
    """목록 확인 후 --yes일 때만 모든 smoke+ 테스트 계정을 삭제합니다."""

    if email_prefix.strip().lower() != SMOKE_EMAIL_PREFIX:
        typer.echo("email-prefix는 smoke+만 허용합니다.", err=True)
        raise typer.Exit(code=1)
    with Session(engine) as session:
        users = list_smoke_users(session)
        if not users:
            typer.echo("Smoke users: 0")
            return
        typer.echo("Delete candidates:")
        for user in users:
            typer.echo(f"- id={user.id}, email={user.email}")
        if not yes:
            typer.echo("Dry run only. Add --yes to delete these smoke users.")
            return
        emails = [user.email for user in users]
        results = [cleanup_smoke_user(session, email) for email in emails]
    typer.echo(f"Cleaned smoke users: {sum(result is not None for result in results)}")


if __name__ == "__main__":
    cli()
