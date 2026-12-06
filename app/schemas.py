from pydantic import BaseModel, Field


class TaskIn(BaseModel):
    title: str = Field(..., min_length=1)
    done: bool = False


class AskIn(BaseModel):
    question: str = Field(..., min_length=1)
