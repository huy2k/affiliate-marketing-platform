from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["publisher", "advertiser", "admin"] = "publisher"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class UserPublic(BaseModel):
    id: UUID
    email: EmailStr
    role: str
    is_active: bool

class ApiKeyResponse(BaseModel):
    api_key: str | None

class UserCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["publisher", "advertiser", "admin"] = "publisher"
    is_active: bool = True

class UserStatusUpdateRequest(BaseModel):
    is_active: bool

class UserAdminResponse(BaseModel):
    id: UUID
    email: EmailStr
    role: str
    is_active: bool
    api_key: str | None
