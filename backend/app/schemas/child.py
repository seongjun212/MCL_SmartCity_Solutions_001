"""자녀 등록, 나이 계산 및 조건 프로필 스키마."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


HouseholdCondition = Literal[
    "multi_child",
    "single_parent",
    "dual_income",
    "multicultural",
    "low_income",
    "veteran",
]
ChildRegion = Literal[
    "횡성군",
    "횡성읍",
    "우천면",
    "안흥면",
    "둔내면",
    "갑천면",
    "청일면",
    "공근면",
    "서원면",
    "강림면",
]


class AgePreviewRequest(BaseModel):
    """저장하지 않고 나이를 계산하기 위한 입력."""

    birth_date: date
    base_date: date = Field(default_factory=date.today, exclude=True)

    @model_validator(mode="after")
    def reject_future_birth_date(self) -> "AgePreviewRequest":
        if self.birth_date > self.base_date:
            raise ValueError("birth_date는 기준일보다 미래일 수 없습니다.")
        return self


class AgePreviewResponse(BaseModel):
    """사용자 앱용 나이 미리보기 응답."""

    birth_date: date
    age_days: int
    age_months: int
    age_years: int
    display_text: str


class ChildCreate(BaseModel):
    """민감정보를 제외한 자녀 등록 입력."""

    nickname: str = Field(min_length=1, max_length=30)
    birth_date: date
    region: ChildRegion | None = None
    household_conditions: list[HouseholdCondition] = Field(
        default_factory=list,
        max_length=6,
    )

    @field_validator("nickname")
    @classmethod
    def normalize_nickname(cls, value: str) -> str:
        nickname = value.strip()
        if not nickname:
            raise ValueError("nickname은 공백일 수 없습니다.")
        return nickname

    @field_validator("household_conditions")
    @classmethod
    def reject_duplicate_conditions(
        cls,
        value: list[HouseholdCondition],
    ) -> list[HouseholdCondition]:
        if len(value) != len(set(value)):
            raise ValueError("household_conditions에는 중복 값을 사용할 수 없습니다.")
        return value

    @model_validator(mode="after")
    def reject_future_birth_date(self) -> "ChildCreate":
        if self.birth_date > date.today():
            raise ValueError("birth_date는 미래일 수 없습니다.")
        return self


class ChildRead(BaseModel):
    """자녀 등록 및 조회 응답."""

    id: int
    nickname: str
    birth_date: date
    region: str | None
    age_days: int
    age_months: int
    age_years: int
    household_conditions: list[str]
    created_at: datetime


class ConditionProfileUpsert(BaseModel):
    """자녀별 추천 조건 저장 입력."""

    household_conditions: list[HouseholdCondition] = Field(max_length=6)

    @field_validator("household_conditions")
    @classmethod
    def reject_duplicate_conditions(
        cls,
        value: list[HouseholdCondition],
    ) -> list[HouseholdCondition]:
        if len(value) != len(set(value)):
            raise ValueError("household_conditions에는 중복 값을 사용할 수 없습니다.")
        return value


class ConditionProfileRead(BaseModel):
    """자녀별 추천 조건 저장 결과."""

    child_id: int
    household_conditions: list[str]
    updated_at: datetime
