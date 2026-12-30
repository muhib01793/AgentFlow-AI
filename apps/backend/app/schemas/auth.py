"""Authentication and user settings Pydantic schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class UserRegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)


class UserSettingsResponse(BaseModel):
    preferred_llm_provider: str
    preferred_model: str
    temperature: str
    theme: str
    enable_memory: bool
    require_tool_approval: bool
    max_workflow_steps: int

    model_config = {"from_attributes": True}


class UserSettingsUpdate(BaseModel):
    preferred_llm_provider: Optional[str] = Field(None, pattern="^(gemini|openai|anthropic)$")
    preferred_model: Optional[str] = Field(None, min_length=2, max_length=100)
    temperature: Optional[str] = None
    theme: Optional[str] = Field(None, pattern="^(dark|light)$")
    enable_memory: Optional[bool] = None
    require_tool_approval: Optional[bool] = None
    max_workflow_steps: Optional[int] = Field(None, ge=1, le=50)
