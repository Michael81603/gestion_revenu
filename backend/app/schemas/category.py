from pydantic import BaseModel, Field

class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    type: str = Field(default="expense")
    color: str = Field(default="#2563EB")

class CategoryOut(BaseModel):
    id: int
    name: str
    type: str
    color: str

    class Config:
        from_attributes = True
