"""Request and response contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ParentRegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=12, max_length=512)
    consent_version: str
    consent_accepted: bool


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=512)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int


class ParentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: str
    created_at: datetime


class AvatarIn(BaseModel):
    skin: str
    hair: str
    hair_colour: str
    top: str
    bottom: str
    accessory: str


class ChildCreateIn(BaseModel):
    nickname: str = Field(min_length=2, max_length=40)
    age: int = Field(ge=5, le=15)
    daily_limit_minutes: int | None = Field(default=None, ge=10, le=120)
    consent_version: str
    consent_accepted: bool


class ChildUpdateIn(BaseModel):
    daily_limit_minutes: int | None = Field(default=None, ge=10, le=120)
    avatar: AvatarIn | None = None


class ChildOut(BaseModel):
    id: str
    nickname: str
    age: int
    avatar: dict[str, str]
    daily_limit_minutes: int
    created_at: datetime


class PlayTokenOut(TokenOut):
    child_id: str


class ActionIn(BaseModel):
    type: Literal["visit", "answer", "collect"]
    location: str | None = Field(default=None, max_length=60)
    choice: int | None = Field(default=None, ge=0, le=3)
    item: str | None = Field(default=None, max_length=60)


class OutcomeOut(BaseModel):
    result: str
    message: str
    completed: bool = False
    next_prompt: str | None = None
    rewards: dict | None = None
    new_achievements: list[str] | None = None


class HintOut(BaseModel):
    hint: str


class HelpOut(BaseModel):
    message: str
    note: str


class HeartbeatIn(BaseModel):
    seconds: int = Field(ge=1, le=60)
