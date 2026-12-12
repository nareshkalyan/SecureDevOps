
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class WorkspaceMemberCreate(BaseModel):
    user_id: int
    role: Literal["editor", "viewer"] = "viewer"


class WorkspaceMemberResponse(BaseModel):
    id: int
    workspace_id: int
    user_id: int
    role: str
    joined_at: datetime

    class Config:
        from_attributes = True

class WorkspaceMemberUpdate(BaseModel):
    role: Literal["editor", "viewer"]