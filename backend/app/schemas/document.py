from datetime import datetime

from pydantic import BaseModel

from app.models.enums import DocumentStatus


class DocumentCreateRequest(BaseModel):
    template_id: str
    data: dict


class DocumentRejectRequest(BaseModel):
    note: str


class DocumentRevokeRequest(BaseModel):
    reason: str


class DocumentReplaceRequest(BaseModel):
    data: dict


class DocumentOut(BaseModel):
    id: str
    institution_id: str
    template_id: str
    data: dict
    status: DocumentStatus
    short_code: str | None
    sha256_hash: str | None
    pdf_path: str | None
    blockchain_tx_hash: str | None
    blockchain_block_number: int | None
    blockchain_revoke_tx_hash: str | None
    prepared_by: str | None
    created_via_api_key_id: str | None
    approved_by: str | None
    review_note: str | None
    issued_at: datetime | None
    revoked_at: datetime | None
    revoke_reason: str | None
    superseded_by_id: str | None
    replaces_document_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class BulkImportResult(BaseModel):
    created: int
    errors: list[str]
