"""사용자 앱의 자녀 및 추천 API."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session

from app.api.dependencies import get_current_user
from app.core.database import get_session
from app.models.user import User
from app.schemas.child import (
    AgePreviewRequest,
    AgePreviewResponse,
    ChildCreate,
    ChildRead,
    ConditionProfileRead,
    ConditionProfileUpsert,
)
from app.schemas.recommendation import RecommendationResponse
from app.services.age import calculate_api_age
from app.services.children import (
    create_child,
    get_child,
    to_child_read,
    upsert_condition_profile,
)
from app.services.recommendation import get_recommendations


router = APIRouter(prefix="/children", tags=["children"])


def _get_child_or_404(session: Session, child_id: int, user_id: int):
    child = get_child(session, child_id, user_id)
    if child is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="자녀를 찾을 수 없습니다.",
        )
    return child


@router.post("/age-preview", response_model=AgePreviewResponse)
async def age_preview(payload: AgePreviewRequest) -> AgePreviewResponse:
    """저장 없이 생년월일 기준 나이를 계산합니다."""

    age = calculate_api_age(payload.birth_date, payload.base_date)
    return AgePreviewResponse(birth_date=payload.birth_date, **age)


@router.post("", response_model=ChildRead, status_code=status.HTTP_201_CREATED)
async def register_child(
    payload: ChildCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> ChildRead:
    """민감정보 없이 추천에 필요한 최소 자녀 정보를 등록합니다."""

    return to_child_read(create_child(session, payload, current_user.id))


@router.get("/{child_id}", response_model=ChildRead)
async def read_child(
    child_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> ChildRead:
    """등록된 자녀와 현재 나이 정보를 조회합니다."""

    return to_child_read(_get_child_or_404(session, child_id, current_user.id))


@router.put("/{child_id}/condition-profile", response_model=ConditionProfileRead)
async def save_condition_profile(
    child_id: int,
    payload: ConditionProfileUpsert,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> ConditionProfileRead:
    """허용된 가구 조건으로 자녀 프로필을 저장하거나 갱신합니다."""

    child = _get_child_or_404(session, child_id, current_user.id)
    return upsert_condition_profile(session, child, payload)


@router.get("/{child_id}/recommendations", response_model=RecommendationResponse)
async def recommendations(
    child_id: int,
    include_closed: bool = Query(default=False),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> RecommendationResponse:
    """자녀 기준의 단순 규칙 기반 추천 후보를 반환합니다."""

    child = _get_child_or_404(session, child_id, current_user.id)
    return get_recommendations(session, child, include_closed=include_closed)
