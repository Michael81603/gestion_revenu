from pydantic import BaseModel, Field
import datetime as dt

class TransactionCreate(BaseModel):
    account_id: int
    category_id: int | None = None
    type: str = Field(default="expense")  # expense/income
    amount: float = Field(gt=0)
    description: str = ""
    date: dt.date
    is_recurring: bool = False
    recur_every_days: int | None = None

class TransactionOut(BaseModel):
    id: int
    account_id: int
    category_id: int | None
    type: str
    amount: float
    description: str
    date: dt.date
    is_recurring: bool
    recur_every_days: int | None

    class Config:
        from_attributes = True
