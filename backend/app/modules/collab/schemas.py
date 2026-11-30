from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AssigneeIn(BaseModel):
    user_id: int | None


class AssigneeOut(BaseModel):
    ticket_id: int
    assignee_id: int | None


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    author_id: int
    body: str
    created_at: datetime
    edited_at: datetime | None


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    ticket_id: int | None
    actor_id: int
    action: str
    payload: dict
    created_at: datetime


class ActivityPage(BaseModel):
    items: list[ActivityOut]
    total: int
    page: int
    page_size: int


class AssignedItem(BaseModel):
    ticket_id: int
    project_id: int
    status: str | None = None  # board column name, e.g. "In Progress"


class ProjectAssignee(BaseModel):
    ticket_id: int
    assignee_id: int


class AssigneeCount(BaseModel):
    assignee_id: int | None
    count: int


class PriorityCount(BaseModel):
    priority: str
    count: int


class StatsOut(BaseModel):
    total: int
    unassigned: int
    per_assignee: list[AssigneeCount]
    per_priority: list[PriorityCount]
