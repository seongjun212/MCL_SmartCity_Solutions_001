"""복지서비스 및 지역 프로그램 상세 조회 API."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.core.database import get_session
from app.schemas.recommendation import RecommendationItemDetail
from app.services.recommendation import get_recommendation_item_detail


router = APIRouter(prefix="/recommendation-items", tags=["recommendations"])


@router.get("/{item_type}/{item_id}", response_model=RecommendationItemDetail)
async def recommendation_item_detail(
    item_type: Literal["welfare", "local_program"],
    item_id: int,
    session: Session = Depends(get_session),
) -> RecommendationItemDetail:
    item = get_recommendation_item_detail(session, item_type, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="서비스 또는 프로그램을 찾을 수 없습니다.",
        )
    return item
