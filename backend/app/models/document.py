import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import DocumentStatus

if TYPE_CHECKING:
    from app.models.institution import Institution
    from app.models.template import DocumentTemplate


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    institution_id: Mapped[str] = mapped_column(String(36), ForeignKey("institutions.id"), nullable=False)
    template_id: Mapped[str] = mapped_column(String(36), ForeignKey("document_templates.id"), nullable=False)

    data: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus), default=DocumentStatus.DRAFT, nullable=False
    )

    # Populated once actually issued (Phase 5: hashing, signing, QR/short-code generation).
    short_code: Mapped[str | None] = mapped_column(String(16), unique=True, nullable=True)
    sha256_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Best-effort blockchain anchoring (see app/services/blockchain.py) — null
    # if anchoring failed or was unreachable; the database remains the source
    # of truth either way.
    blockchain_tx_hash: Mapped[str | None] = mapped_column(String(80), nullable=True)
    blockchain_block_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    blockchain_revoke_tx_hash: Mapped[str | None] = mapped_column(String(80), nullable=True)

    # Null when the draft originated from the integration API rather than a
    # staff member (see app/api/routes/integration.py) — it must still go
    # through the normal submit/approve/issue flow by staff either way.
    prepared_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("staff_users.id"), nullable=True)
    created_via_api_key_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("api_keys.id"), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("staff_users.id"), nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoke_reason: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    superseded_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("documents.id"), nullable=True)
    replaces_document_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("documents.id"), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    institution: Mapped["Institution"] = relationship()
    template: Mapped["DocumentTemplate"] = relationship()
