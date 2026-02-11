from pydantic import BaseModel, Field

class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: str = Field(default="cash")
    balance: float = 0

class AccountOut(BaseModel):
    id: int
    name: str
    kind: str
    balance: float

    class Config:
        from_attributes = True
