from datetime import datetime
from typing import Literal

from pydantic import BaseModel

VerificationResultStatus = Literal["valid", "revoked", "superseded", "not_found"]


class VerificationResponse(BaseModel):
    result: VerificationResultStatus
    document_id: str | None = None
    institution_name: str | None = None
    document_type: str | None = None
    holder_data: dict | None = None
    short_code: str | None = None
    sha256_hash: str | None = None
    issued_at: datetime | None = None
    revoked_at: datetime | None = None
    revoke_reason: str | None = None
    superseded_by_id: str | None = None
    signature_intact: bool | None = None
    blockchain_proof: dict | None = None  # populated in Phase 7


class HashCheckRequest(BaseModel):
    sha256_hash: str


class ReportSuspiciousRequest(BaseModel):
    document_id: str | None = None
    short_code: str | None = None
    message: str
