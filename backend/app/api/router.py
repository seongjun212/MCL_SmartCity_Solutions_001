"""PoC 공개 API 라우터 조합."""

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.children import router as children_router
from app.api.routes.recommendation_items import router as recommendation_items_router
from app.schemas.service import SampleService
from app.services.sample_service import load_sample_services


api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(children_router)
api_router.include_router(recommendation_items_router)


@api_router.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    """프로세스 상태 확인용 엔드포인트."""

    return {"status": "ok"}


@api_router.get(
    "/sample-services",
    response_model=list[SampleService],
    tags=["services"],
)
async def sample_services() -> list[SampleService]:
    """외부 API 대신 로컬 seed의 프로그램 목록을 반환합니다."""

    return list(load_sample_services())
