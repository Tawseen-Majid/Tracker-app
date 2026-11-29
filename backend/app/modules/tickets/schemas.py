from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TicketType = Literal["bug", "task", "story"]
Priority = Literal["low", "medium", "high", "urgent"]


def _clean_labels(v: list[str] | None) -> list[str] | None:
    if v is None:
        return None
    out: list[str] = []
    for label in v:
        label = label.strip()
        if label and label not in out:
            out.append(label[:30])
    return out[:20]


class TicketCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=20000)
    type: TicketType = "task"
    priority: Priority = "medium"
    labels: list[str] = Field(default_factory=list)
    due_date: date | None = None

    _labels = field_validator("labels")(classmethod(lambda cls, v: _clean_labels(v)))


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=20000)
    type: TicketType | None = None
    priority: Priority | None = None
    labels: list[str] | None = None
    due_date: date | None = None

    _labels = field_validator("labels")(classmethod(lambda cls, v: _clean_labels(v)))


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    number: int
    title: str
    description: str
    type: TicketType
    priority: Priority
    labels: list[str]
    due_date: date | None
    reporter_id: int
    created_at: datetime
    updated_at: datetime


class TicketPage(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int
