from pydantic import BaseModel, Field


class TaskIn(BaseModel):
    # min_length=1 заставляет FastAPI автоматически возвращать 422 при пустой строке
    title: str = Field(..., min_length=1)
    done: bool = False


class AskIn(BaseModel):
    question: str = Field(..., min_length=1)
