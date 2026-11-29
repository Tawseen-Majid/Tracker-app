from pydantic import BaseModel, Field


class CardOut(BaseModel):
    ticket_id: int
    position: int


class ColumnOut(BaseModel):
    id: int
    name: str
    position: int
    cards: list[CardOut]


class BoardOut(BaseModel):
    columns: list[ColumnOut]


class ColumnCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class ColumnUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class ColumnOrder(BaseModel):
    column_ids: list[int]


class CardMove(BaseModel):
    column_id: int
    position: int = Field(ge=0)
