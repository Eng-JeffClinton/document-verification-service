from datetime import datetime

from pydantic import BaseModel


class ApiKeyCreateRequest(BaseModel):
    label: str


class ApiKeyOut(BaseModel):
    id: str
    label: str
    key_prefix: str
    created_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None

    model_config = {"from_attributes": True}


class ApiKeyCreateResponse(BaseModel):
    api_key: ApiKeyOut
    raw_key: str  # shown exactly once
