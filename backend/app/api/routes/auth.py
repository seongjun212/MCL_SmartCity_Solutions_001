"""PoC 회원가입, 로그인, 로그아웃 및 현재 사용자 API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.dependencies import AuthContext, get_auth_context
from app.core.database import get_session
from app.models.child import Child
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    MeResponse,
    SignupRequest,
    SignupResponse,
)
from app.services.auth import deactivate_session, login, signup
from app.services.children import to_child_read


router = APIRouter(tags=["auth"])


@router.post("/auth/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
async def signup_route(
    payload: SignupRequest,
    session: Session = Depends(get_session),
) -> SignupResponse:
    result = signup(session, payload)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="이미 가입된 이메일입니다.",
        )
    return result


@router.post("/auth/login", response_model=LoginResponse)
async def login_route(
    payload: LoginRequest,
    session: Session = Depends(get_session),
) -> LoginResponse:
    result = login(session, payload.email, payload.password)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="이메일 또는 비밀번호가 올바르지 않습니다.",
        )
    return result


@router.get("/me", response_model=MeResponse)
async def me(
    context: AuthContext = Depends(get_auth_context),
    session: Session = Depends(get_session),
) -> MeResponse:
    children = session.exec(
        select(Child).where(Child.user_id == context.user.id).order_by(Child.id)
    ).all()
    return MeResponse(
        id=context.user.id,
        email=context.user.email,
        display_name=context.user.display_name,
        children=[to_child_read(child) for child in children],
    )


@router.post("/auth/logout", response_model=LogoutResponse)
async def logout(
    context: AuthContext = Depends(get_auth_context),
    session: Session = Depends(get_session),
) -> LogoutResponse:
    deactivate_session(session, context.user_session)
    return LogoutResponse(message="로그아웃되었습니다.")
