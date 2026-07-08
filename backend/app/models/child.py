"""최소 수집 원칙을 적용한 자녀 모델."""

from datetime import UTC, date, datetime

from sqlalchemy import JSON, Column, DateTime
from sqlmodel import Field, SQLModel


class Child(SQLModel, table=True):
    """추천 계산에 필요한 최소 자녀 정보만 저장합니다."""

    __tablename__ = "children"

    id: int | None = Field(default=None, primary_key=True)
    # 기존 PoC 데이터는 소유자가 없을 수 있으며 신규 API 데이터는 항상 설정합니다.
    user_id: int | None = Field(default=None, foreign_key="users.id", index=True)
    nickname: str = Field(max_length=30, index=True)
    birth_date: date
    region: str | None = Field(default=None, max_length=50, index=True)
    household_conditions: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSON, nullable=False),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
    )


class UserConditionProfile(SQLModel, table=True):
    """추천 조건을 자녀 기본정보와 분리해 저장합니다."""

    __tablename__ = "user_condition_profiles"

    id: int | None = Field(default=None, primary_key=True)
    child_id: int = Field(
        foreign_key="children.id",
        unique=True,
        index=True,
    )
    household_conditions: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSON, nullable=False),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
    )
