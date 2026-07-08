"""로컬 DB를 사용하는 최소 규칙 기반 추천 후보 조회."""

from datetime import date
from typing import Any

from sqlmodel import Session, select

from app.models.child import Child, UserConditionProfile
from app.models.service import LocalProgram, WelfareService
from app.schemas.recommendation import (
    RecommendationChild,
    RecommendationItem,
    RecommendationItemDetail,
    RecommendationResponse,
)
from app.services.age import calculate_api_age


CONDITION_ALIASES = {
    "다자녀": "multi_child",
    "한부모": "single_parent",
    "저소득": "low_income",
}
UNRESTRICTED_CONDITIONS = {"전체", "all"}


def get_application_status(
    application_start: date,
    application_end: date,
    base_date: date,
) -> str:
    """기준일에 따른 신청 상태를 반환합니다."""

    if base_date < application_start:
        return "upcoming"
    if base_date <= application_end:
        return "open"
    return "closed"


def _normalized_conditions(conditions: list[str]) -> set[str]:
    return {CONDITION_ALIASES.get(condition, condition) for condition in conditions}


def _reason(
    item_type: str,
    service_conditions: list[str],
    child_conditions: set[str],
) -> str:
    base = (
        "자녀 연령 조건에 해당합니다."
        if item_type == "welfare"
        else "자녀 연령 조건에 해당하는 지역 프로그램입니다."
    )
    normalized = _normalized_conditions(service_conditions)
    restricted = normalized - UNRESTRICTED_CONDITIONS
    overlap = sorted(restricted & child_conditions)
    if overlap:
        return f"{base} 자녀 가구 조건({', '.join(overlap)})과 일치합니다."
    if restricted:
        return f"{base} 가구 조건은 신청 전에 추가 확인이 필요합니다."
    return base


def _load_candidates(
    session: Session,
    model: Any,
    age_months: int,
    base_date: date,
    include_closed: bool,
) -> list[Any]:
    statement = select(model).where(
        model.review_status == "approved",
        model.is_active.is_(True),
        model.min_age_months <= age_months,
        model.max_age_months >= age_months,
    )
    if not include_closed:
        statement = statement.where(model.application_end >= base_date)
    return list(session.exec(statement.order_by(model.application_start, model.id)).all())


def get_recommendations(
    session: Session,
    child: Child,
    include_closed: bool = False,
    base_date: date | None = None,
) -> RecommendationResponse:
    """승인·활성·연령·신청기간 조건으로 실시간 후보를 반환합니다."""

    today = base_date or date.today()
    age = calculate_api_age(child.birth_date, today)
    age_months = int(age["age_months"])
    profile = session.exec(
        select(UserConditionProfile).where(UserConditionProfile.child_id == child.id)
    ).first()
    conditions = (
        profile.household_conditions if profile is not None else child.household_conditions
    )
    child_conditions = _normalized_conditions(list(conditions))

    items: list[RecommendationItem] = []
    for item_type, model in (
        ("welfare", WelfareService),
        ("local_program", LocalProgram),
    ):
        for service in _load_candidates(
            session,
            model,
            age_months,
            today,
            include_closed,
        ):
            items.append(
                RecommendationItem(
                    item_type=item_type,
                    id=service.id,
                    title=service.title,
                    provider=service.provider,
                    application_status=get_application_status(
                        service.application_start,
                        service.application_end,
                        today,
                    ),
                    application_start=service.application_start,
                    application_end=service.application_end,
                    summary=_reason(
                        item_type,
                        list(service.household_conditions),
                        child_conditions,
                    ),
                )
            )

    return RecommendationResponse(
        child=RecommendationChild(
            id=child.id,
            nickname=child.nickname,
            birth_date=child.birth_date,
            region=child.region,
            age_days=int(age["age_days"]),
            age_months=age_months,
            age_years=int(age["age_years"]),
            display_text=str(age["display_text"]),
        ),
        items=items,
    )


def get_recommendation_item_detail(
    session: Session,
    item_type: str,
    item_id: int,
    base_date: date | None = None,
) -> RecommendationItemDetail | None:
    """복지서비스 또는 지역 프로그램의 사용자 앱 상세 정보를 조회합니다."""

    model = WelfareService if item_type == "welfare" else LocalProgram
    service = session.get(model, item_id)
    if service is None:
        return None
    today = base_date or date.today()
    return RecommendationItemDetail(
        item_type=item_type,
        id=service.id,
        title=service.title,
        description=service.description,
        provider=service.provider,
        region=service.region,
        min_age_months=service.min_age_months,
        max_age_months=service.max_age_months,
        target_description=service.target_description,
        household_conditions=list(service.household_conditions),
        application_status=get_application_status(
            service.application_start,
            service.application_end,
            today,
        ),
        application_start=service.application_start,
        application_end=service.application_end,
        official_url=service.official_url,
        contact_phone=service.contact_phone,
        review_status=service.review_status,
        is_active=service.is_active,
    )
