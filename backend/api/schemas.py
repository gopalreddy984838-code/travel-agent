from typing import Any
from pydantic import BaseModel, Field

class DraftRequest(BaseModel):
    user_id: str = Field(default="demo_user", min_length=1, max_length=128)
    thread_id: str | None = Field(default=None, max_length=200)
    query: str = Field(min_length=1, max_length=12000)

class ApprovalRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=200)
    approved: bool
    feedback: str = Field(default="", max_length=12000)

class TravelResponse(BaseModel):
    thread_id: str
    status: str
    result: dict[str, Any]
