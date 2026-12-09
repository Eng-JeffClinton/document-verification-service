from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import PaymentProvider, PaymentPurpose, PaymentStatus


class PurchaseCreditsRequest(BaseModel):
    provider: PaymentProvider
    phone_number: str
    credits: int = Field(gt=0, le=1000)


class PaymentOut(BaseModel):
    id: str
    institution_id: str
    initiated_by: str
    provider: PaymentProvider
    purpose: PaymentPurpose
    phone_number: str
    amount_xaf: int
    credits_purchased: int
    status: PaymentStatus
    provider_reference: str | None
    failure_reason: str | None
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class PurchaseCreditsResponse(BaseModel):
    payment: PaymentOut
    institution_credits_balance: int
