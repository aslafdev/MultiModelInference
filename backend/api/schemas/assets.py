from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime


class Asset(BaseModel):
    asset_id: str
    display_name: str
    status: Literal["processing", "ready", "error"]
    files_count: int = Field(..., ge=0)
    files: Optional[List[str]] = None
    error_message: Optional[str] = None
    created_at: datetime