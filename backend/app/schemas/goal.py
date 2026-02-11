from pydantic import BaseModel, Field
import datetime as dt

class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    target_amount: float = Field(gt=0)
    current_amount: float = 0
    target_date: dt.date | None = None

class GoalOut(BaseModel):
    id: int
    name: str
    target_amount: float
    current_amount: float
    target_date: dt.date | None

    class Config:
        from_attributes = True
