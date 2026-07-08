"""PoC 회원가입, 로그인 및 현재 사용자 응답 스키마."""

import re

from pydantic import BaseModel, Field, field_validator

from app.schemas.child import ChildCreate, ChildRead


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SignupRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=50)
    child: ChildCreate

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(email):
            raise ValueError("유효한 이메일 형식이 아닙니다.")
        return email

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str) -> str:
        display_name = value.strip()
        if not display_name:
            raise ValueError("display_name은 공백일 수 없습니다.")
        return display_name


class SignupResponse(BaseModel):
    user_id: int
    child_id: int
    email: str
    display_name: str


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthUser(BaseModel):
    id: int
    email: str
    display_name: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUser


class MeResponse(AuthUser):
    children: list[ChildRead]


class LogoutResponse(BaseModel):
    message: str
