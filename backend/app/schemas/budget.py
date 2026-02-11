from pydantic import BaseModel, Field
import datetime as dt

class BudgetCreate(BaseModel):
    category_id: int
    month: dt.date  # use first day of month recommended
    limit_amount: float = Field(gt=0)

class BudgetOut(BaseModel):
    id: int
    category_id: int
    month: dt.date
    limit_amount: float

    class Config:
        from_attributes = True

class BudgetStatus(BaseModel):
    category_id: int
    month: dt.date
    limit_amount: float
    spent_amount: float
    remaining: float
    exceeded: bool
