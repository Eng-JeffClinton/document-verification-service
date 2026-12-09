from datetime import datetime

from pydantic import BaseModel


class TemplateCreateRequest(BaseModel):
    name: str
    description: str | None = None
    layout: dict = {}


class TemplateUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    layout: dict | None = None
    is_active: bool | None = None


class TemplateOut(BaseModel):
    id: str
    institution_id: str
    name: str
    description: str | None
    layout: dict
    is_active: bool
    created_by: str
    created_at: datetime

    model_config = {"from_attributes": True}
