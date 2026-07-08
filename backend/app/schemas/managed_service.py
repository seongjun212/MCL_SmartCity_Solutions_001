"""DB에 저장되는 운영 서비스 스키마."""

from datetime import date

from pydantic import BaseModel, ConfigDict


class ManagedServiceRead(BaseModel):
    """관리 도구용 서비스 조회 형태."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: str
    title: str
    category: str
    region: str
    application_start: date
    application_end: date
    review_status: str
    is_active: bool
    status: str
