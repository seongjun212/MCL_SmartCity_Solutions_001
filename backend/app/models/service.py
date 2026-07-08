"""복지서비스, 지역 프로그램 및 추천 결과 모델."""

from datetime import UTC, date, datetime

from sqlalchemy import JSON, CheckConstraint, DateTime
from sqlmodel import Field, SQLModel


class ServiceBase(SQLModel):
    """두 서비스 테이블이 공유하는 PoC 필드."""

    source_id: str = Field(max_length=80, unique=True, index=True)
    title: str = Field(max_length=200, index=True)
    category: str = Field(max_length=30, index=True)
    provider: str = Field(max_length=100)
    region: str = Field(max_length=50, index=True)
    min_age_months: int = Field(ge=0)
    max_age_months: int = Field(ge=0)
    household_conditions: list[str] = Field(
        default_factory=list,
        sa_type=JSON,
        nullable=False,
    )
    application_start: date
    application_end: date
    description: str = Field(max_length=1000)
    target_description: str | None = Field(default=None, max_length=1000)
    official_url: str | None = Field(default=None, max_length=500)
    contact_phone: str | None = Field(default=None, max_length=50)
    review_status: str = Field(default="pending", max_length=20, index=True)
    is_active: bool = Field(default=True, index=True)
    # 기존 PoC API와의 호환성을 위해 유지합니다. CLI 활성 여부는 is_active를 사용합니다.
    status: str = Field(default="active", max_length=20, index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
    )


class WelfareService(ServiceBase, table=True):
    """중앙·지방정부 복지 지원 서비스."""

    __tablename__ = "welfare_services"
    __table_args__ = (
        CheckConstraint("min_age_months >= 0", name="ck_welfare_services_min_age_nonnegative"),
        CheckConstraint(
            "max_age_months >= min_age_months",
            name="ck_welfare_services_age_range",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


class LocalProgram(ServiceBase, table=True):
    """횡성군 및 지역기관 프로그램."""

    __tablename__ = "local_programs"
    __table_args__ = (
        CheckConstraint("min_age_months >= 0", name="ck_local_programs_min_age_nonnegative"),
        CheckConstraint(
            "max_age_months >= min_age_months",
            name="ck_local_programs_age_range",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


class ServiceMatchResult(SQLModel, table=True):
    """추천 후보 산출 근거를 저장하는 최소 결과 모델."""

    __tablename__ = "service_match_results"
    __table_args__ = (
        CheckConstraint(
            "(welfare_service_id IS NOT NULL AND local_program_id IS NULL) OR "
            "(welfare_service_id IS NULL AND local_program_id IS NOT NULL)",
            name="ck_service_match_results_one_target",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="children.id", index=True)
    welfare_service_id: int | None = Field(
        default=None,
        foreign_key="welfare_services.id",
        index=True,
    )
    local_program_id: int | None = Field(
        default=None,
        foreign_key="local_programs.id",
        index=True,
    )
    score: float = Field(default=0.0, ge=0.0)
    reason: str = Field(default="", max_length=500)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
    )
