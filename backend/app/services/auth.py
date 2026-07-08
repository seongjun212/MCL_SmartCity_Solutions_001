"""표준 라이브러리 기반 PoC 계정 및 세션 처리."""

import base64
import binascii
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from app.models.child import Child, UserConditionProfile
from app.models.user import User, UserSession
from app.schemas.auth import LoginResponse, SignupRequest, SignupResponse


PBKDF2_ITERATIONS = 600_000
SESSION_TTL = timedelta(days=30)


def hash_password(password: str) -> str:
    """개별 salt를 사용하는 PBKDF2-HMAC-SHA256 문자열을 생성합니다."""

    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str) -> bool:
    """저장된 PBKDF2 문자열과 입력 비밀번호를 상수 시간으로 비교합니다."""

    try:
        algorithm, iterations, salt_text, digest_text = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            int(iterations),
        )
    except (ValueError, TypeError, binascii.Error):
        return False
    return hmac.compare_digest(actual, expected)


def signup(session: Session, payload: SignupRequest) -> SignupResponse | None:
    """사용자, 첫 자녀, 자가 선택 조건 프로필을 한 transaction으로 저장합니다."""

    existing = session.exec(select(User).where(User.email == payload.email)).first()
    if existing is not None:
        return None

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
    )
    session.add(user)
    session.flush()
    child = Child(user_id=user.id, **payload.child.model_dump())
    session.add(child)
    session.flush()
    profile = UserConditionProfile(
        child_id=child.id,
        household_conditions=list(payload.child.household_conditions),
    )
    session.add(profile)
    session.commit()
    session.refresh(user)
    session.refresh(child)
    return SignupResponse(
        user_id=user.id,
        child_id=child.id,
        email=user.email,
        display_name=user.display_name,
    )


def login(session: Session, email: str, password: str) -> LoginResponse | None:
    """계정 검증 후 만료 시각이 있는 무작위 bearer token을 발급합니다."""

    user = session.exec(select(User).where(User.email == email)).first()
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        return None
    now = datetime.now(UTC)
    user_session = UserSession(
        user_id=user.id,
        access_token=secrets.token_urlsafe(32),
        created_at=now,
        expires_at=now + SESSION_TTL,
    )
    session.add(user_session)
    session.commit()
    session.refresh(user_session)
    return LoginResponse(
        access_token=user_session.access_token,
        user={
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
        },
    )


def get_active_session(session: Session, access_token: str) -> UserSession | None:
    """활성·미만료 세션을 조회합니다."""

    user_session = session.exec(
        select(UserSession).where(
            UserSession.access_token == access_token,
            UserSession.is_active.is_(True),
        )
    ).first()
    if user_session is None:
        return None
    expires_at = user_session.expires_at
    now = datetime.now(UTC)
    if expires_at.tzinfo is None:
        now = now.replace(tzinfo=None)
    if expires_at <= now:
        user_session.is_active = False
        session.add(user_session)
        session.commit()
        return None
    return user_session


def deactivate_session(session: Session, user_session: UserSession) -> None:
    user_session.is_active = False
    session.add(user_session)
    session.commit()
