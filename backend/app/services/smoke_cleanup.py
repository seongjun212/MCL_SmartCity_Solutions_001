"""PoC smoke test 계정만 제한적으로 조회·삭제하는 내부 정리 로직."""

from dataclasses import dataclass

from sqlmodel import Session, delete, select

from app.models.child import Child, UserConditionProfile
from app.models.service import ServiceMatchResult
from app.models.user import User, UserSession


SMOKE_EMAIL_PREFIX = "smoke+"


@dataclass(frozen=True)
class CleanupResult:
    email: str
    user_id: int
    child_count: int
    session_count: int
    profile_count: int
    match_count: int


def is_smoke_email(email: str) -> bool:
    return email.strip().lower().startswith(SMOKE_EMAIL_PREFIX)


def list_smoke_users(session: Session) -> list[User]:
    """명시된 smoke+ 식별 패턴의 사용자만 반환합니다."""

    return list(
        session.exec(
            select(User)
            .where(User.email.startswith(SMOKE_EMAIL_PREFIX))
            .order_by(User.id)
        ).all()
    )


def cleanup_smoke_user(session: Session, email: str) -> CleanupResult | None:
    """정확한 smoke 이메일 사용자의 종속 데이터와 계정만 삭제합니다."""

    normalized_email = email.strip().lower()
    if not is_smoke_email(normalized_email):
        raise ValueError("cleanup 대상 email은 smoke+로 시작해야 합니다.")
    user = session.exec(select(User).where(User.email == normalized_email)).first()
    if user is None:
        return None

    child_ids = list(
        session.exec(select(Child.id).where(Child.user_id == user.id)).all()
    )
    sessions = list(
        session.exec(select(UserSession.id).where(UserSession.user_id == user.id)).all()
    )
    profile_count = 0
    match_count = 0
    session.exec(delete(UserSession).where(UserSession.user_id == user.id))
    if child_ids:
        profile_ids = list(
            session.exec(
                select(UserConditionProfile.id).where(
                    UserConditionProfile.child_id.in_(child_ids)
                )
            ).all()
        )
        match_ids = list(
            session.exec(
                select(ServiceMatchResult.id).where(
                    ServiceMatchResult.child_id.in_(child_ids)
                )
            ).all()
        )
        profile_count = len(profile_ids)
        match_count = len(match_ids)
        session.exec(
            delete(UserConditionProfile).where(
                UserConditionProfile.child_id.in_(child_ids)
            )
        )
        session.exec(
            delete(ServiceMatchResult).where(
                ServiceMatchResult.child_id.in_(child_ids)
            )
        )
        session.exec(delete(Child).where(Child.id.in_(child_ids)))
    session.delete(user)
    session.commit()
    return CleanupResult(
        email=normalized_email,
        user_id=user.id,
        child_count=len(child_ids),
        session_count=len(sessions),
        profile_count=profile_count,
        match_count=match_count,
    )
