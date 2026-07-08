"""인증된 사용자와 세션을 제공하는 API 의존성."""

from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.core.database import get_session
from app.models.user import User, UserSession
from app.services.auth import get_active_session


bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User
    user_session: UserSession


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="유효한 Bearer 토큰이 필요합니다.",
        )
    user_session = get_active_session(session, credentials.credentials)
    user = session.get(User, user_session.user_id) if user_session is not None else None
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="토큰이 유효하지 않거나 만료되었습니다.",
        )
    return AuthContext(user=user, user_session=user_session)


async def get_current_user(context: AuthContext = Depends(get_auth_context)) -> User:
    return context.user
