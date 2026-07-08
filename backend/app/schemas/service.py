"""샘플 서비스 응답 스키마."""

from datetime import date
from typing import Literal

from pydantic import BaseModel


ServiceCategory = Literal["복지서비스", "지역프로그램"]
HouseholdCondition = Literal["전체", "다자녀", "한부모", "저소득"]


class SampleService(BaseModel):
    """향후 추천 규칙에 사용할 서비스 기본 정보."""

    id: str
    title: str
    category: ServiceCategory
    provider: str
    region: str
    min_age_months: int
    max_age_months: int
    household_conditions: list[HouseholdCondition]
    application_start: date
    application_end: date
    description: str
    target_description: str | None = None
    official_url: str | None = None
    contact_phone: str | None = None
    review_status: Literal["pending", "approved"] = "pending"
    is_active: bool = True
