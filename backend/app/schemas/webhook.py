from datetime import datetime

from pydantic import BaseModel, HttpUrl


class WebhookCreateRequest(BaseModel):
    url: HttpUrl


class WebhookOut(BaseModel):
    id: str
    url: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class WebhookCreateResponse(BaseModel):
    webhook: WebhookOut
    secret: str  # shown exactly once
