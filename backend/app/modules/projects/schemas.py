from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["viewer", "member", "admin"]


class ProjectCreate(BaseModel):
    key: str = Field(pattern=r"^[A-Z]{2,5}$", description="2 to 5 uppercase letters")
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=5000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)


class ProjectOut(BaseModel):
    id: int
    key: str
    name: str
    description: str
    created_by: int
    created_at: datetime
    my_role: Role


class MemberIn(BaseModel):
    user_id: int
    role: Role = "member"


class MemberUpdate(BaseModel):
    role: Role


class MemberOut(BaseModel):
    user_id: int
    role: Role
