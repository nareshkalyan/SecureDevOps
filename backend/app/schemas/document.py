
from pydantic import BaseModel
from datetime import datetime


class DocumentResponse(BaseModel):
    id: int
    original_filename: str
    content_type: str | None
    file_size: int
    workspace_id: int
    uploaded_by: int
    uploaded_at: datetime

    class Config:
        from_attributes = True
