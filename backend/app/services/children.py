"""자녀 저장, 조회 및 조건 프로필 서비스."""

from datetime import UTC, date, datetime

from sqlmodel import Session, select

from app.models.child import Child, UserConditionProfile
from app.models.user import User
from app.schemas.child import (
    ChildCreate,
    ChildRead,
    ConditionProfileRead,
    ConditionProfileUpsert,
)
from app.services.age import calculate_api_age


def create_child(session: Session, payload: ChildCreate, user_id: int) -> Child:
    """검증된 최소 정보로 자녀를 등록합니다."""

    child = Child(user_id=user_id, **payload.model_dump())
    session.add(child)
    session.commit()
    session.refresh(child)
    return child


def get_child(session: Session, child_id: int, user_id: int) -> Child | None:
    """식별자와 소유 사용자로 자녀를 조회합니다."""

    return session.exec(
        select(Child).where(Child.id == child_id, Child.user_id == user_id)
    ).first()


def to_child_read(child: Child, base_date: date | None = None) -> ChildRead:
    """DB 자녀 모델에 현재 나이 파생값을 결합합니다."""

    age = calculate_api_age(child.birth_date, base_date or date.today())
    return ChildRead(
        id=child.id,
        nickname=child.nickname,
        birth_date=child.birth_date,
        region=child.region,
        household_conditions=list(child.household_conditions),
        created_at=child.created_at,
        age_days=int(age["age_days"]),
        age_months=int(age["age_months"]),
        age_years=int(age["age_years"]),
    )


def upsert_condition_profile(
    session: Session,
    child: Child,
    payload: ConditionProfileUpsert,
) -> ConditionProfileRead:
    """조건 프로필을 저장하거나 갱신하고 자녀의 조건 목록과 동기화합니다."""

    profile = session.exec(
        select(UserConditionProfile).where(UserConditionProfile.child_id == child.id)
    ).first()
    now = datetime.now(UTC)
    conditions = list(payload.household_conditions)
    if profile is None:
        profile = UserConditionProfile(
            child_id=child.id,
            household_conditions=conditions,
            created_at=now,
            updated_at=now,
        )
    else:
        profile.household_conditions = conditions
        profile.updated_at = now

    child.household_conditions = conditions
    session.add(profile)
    session.add(child)
    session.commit()
    session.refresh(profile)
    return ConditionProfileRead(
        child_id=profile.child_id,
        household_conditions=list(profile.household_conditions),
        updated_at=profile.updated_at,
    )


def list_orphan_children(session: Session) -> list[Child]:
    """인증 도입 전에 생성되어 소유자가 없는 자녀를 반환합니다."""

    return list(
        session.exec(select(Child).where(Child.user_id.is_(None)).order_by(Child.id)).all()
    )


def assign_child_owner(
    session: Session,
    child_id: int,
    user_id: int,
) -> tuple[Child | None, str | None]:
    """PoC 데이터 정리 목적으로 무소유 자녀를 기존 사용자에게 연결합니다."""

    child = session.get(Child, child_id)
    if child is None:
        return None, f"Child not found: child_id={child_id}"
    user = session.get(User, user_id)
    if user is None:
        return None, f"User not found: user_id={user_id}"
    if child.user_id is not None:
        return None, f"Child already has an owner: child_id={child_id}, user_id={child.user_id}"
    child.user_id = user.id
    session.add(child)
    session.commit()
    session.refresh(child)
    return child, None
