from datetime import datetime

from pydantic import BaseModel


class AuditLogEntryOut(BaseModel):
    id: int
    institution_id: str | None
    document_id: str | None
    actor_staff_id: str | None
    action: str
    details: dict
    prev_hash: str
    entry_hash: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChainVerificationResult(BaseModel):
    intact: bool
    broken_at_entry_id: int | None
    entries_checked: int
