import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UserRegisterRequest(BaseModel):
    """Schema for user registration request."""

    email: EmailStr = Field(..., max_length=255, description="User email address")
    username: str = Field(..., min_length=3, max_length=100, description="Unique username")
    password: str = Field(..., min_length=6, description="Plain text password")


class UserLoginRequest(BaseModel):
    """Schema for user login request."""

    email: EmailStr = Field(..., max_length=255, description="User email address")
    password: str = Field(..., description="Plain text password")


class UserResponse(BaseModel):
    """Schema for safe user profile response (excluding sensitive credentials)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    username: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Schema for JWT authentication token response."""

    access_token: str
    token_type: str = "bearer"


# Aliases for convenience and backward compatibility
UserRegister = UserRegisterRequest
UserCreate = UserRegisterRequest
UserLogin = UserLoginRequest
LoginRequest = UserLoginRequest
Token = TokenResponse
