"""규칙 기반 추천 목록과 상세 응답 스키마."""

from datetime import date
from typing import Literal

from pydantic import BaseModel


ItemType = Literal["welfare", "local_program"]
ApplicationStatus = Literal["open", "upcoming", "closed"]


class RecommendationChild(BaseModel):
    id: int
    nickname: str
    birth_date: date
    region: str | None
    age_days: int
    age_months: int
    age_years: int
    display_text: str


class RecommendationItem(BaseModel):
    item_type: ItemType
    id: int
    title: str
    provider: str
    application_status: ApplicationStatus
    application_start: date
    application_end: date
    summary: str


class RecommendationResponse(BaseModel):
    child: RecommendationChild
    items: list[RecommendationItem]


class RecommendationItemDetail(BaseModel):
    item_type: ItemType
    id: int
    title: str
    description: str
    provider: str
    region: str
    min_age_months: int
    max_age_months: int
    target_description: str | None
    household_conditions: list[str]
    application_status: ApplicationStatus
    application_start: date
    application_end: date
    official_url: str | None
    contact_phone: str | None
    review_status: str
    is_active: bool
