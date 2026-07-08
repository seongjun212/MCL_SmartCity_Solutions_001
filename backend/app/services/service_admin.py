"""seed 적재와 서비스 운영 상태 변경 로직."""

from datetime import UTC, datetime

from sqlmodel import Session, select

from app.models.service import LocalProgram, WelfareService
from app.services.sample_service import load_sample_services


ServiceRecord = WelfareService | LocalProgram


def seed_services(session: Session) -> int:
    """샘플 데이터를 서비스 유형별 중복 기준으로 적재합니다."""

    inserted = 0
    for item in load_sample_services():
        if item.category == "지역프로그램":
            model = LocalProgram
            duplicate_filter = (
                LocalProgram.title == item.title,
                LocalProgram.provider == item.provider,
            )
        else:
            model = WelfareService
            duplicate_filter = (WelfareService.source_id == item.id,)

        existing = session.exec(select(model).where(*duplicate_filter)).first()
        if existing is not None:
            existing.review_status = item.review_status
            existing.is_active = item.is_active
            existing.target_description = item.target_description
            existing.official_url = item.official_url
            existing.contact_phone = item.contact_phone
            existing.updated_at = datetime.now(UTC)
            session.add(existing)
            continue
        session.add(
            model(
                source_id=item.id,
                title=item.title,
                category=item.category,
                provider=item.provider,
                region=item.region,
                min_age_months=item.min_age_months,
                max_age_months=item.max_age_months,
                household_conditions=list(item.household_conditions),
                application_start=item.application_start,
                application_end=item.application_end,
                description=item.description,
                target_description=item.target_description,
                official_url=item.official_url,
                contact_phone=item.contact_phone,
                review_status=item.review_status,
                is_active=item.is_active,
            )
        )
        inserted += 1
    session.commit()
    return inserted


def _get_service(
    session: Session,
    item_type: str,
    item_id: int,
) -> ServiceRecord | None:
    """명시한 유형의 서비스 테이블에서 ID를 찾습니다."""

    model = WelfareService if item_type == "welfare" else LocalProgram
    return session.get(model, item_id)


def set_review_status(
    session: Session,
    item_type: str,
    item_id: int,
    review_status: str,
) -> ServiceRecord | None:
    """서비스 검수 상태를 변경합니다."""

    service = _get_service(session, item_type, item_id)
    if service is None:
        return None
    service.review_status = review_status
    service.updated_at = datetime.now(UTC)
    session.add(service)
    session.commit()
    session.refresh(service)
    return service


def set_service_active(
    session: Session,
    item_type: str,
    item_id: int,
    is_active: bool,
) -> ServiceRecord | None:
    """서비스 활성 여부를 변경합니다."""

    service = _get_service(session, item_type, item_id)
    if service is None:
        return None
    service.is_active = is_active
    service.updated_at = datetime.now(UTC)
    session.add(service)
    session.commit()
    session.refresh(service)
    return service
