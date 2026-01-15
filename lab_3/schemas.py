from __future__ import annotations

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    password: str = Field(min_length=1)


class LoginRequest(BaseModel):
    email_or_phone: str = Field(min_length=1)
    password: str = Field(min_length=1)


class CreateChatRequest(BaseModel):
    user_id: int = Field(gt=0)


class SendMessageRequest(BaseModel):
    text: str = Field(min_length=1)
