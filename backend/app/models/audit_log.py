from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

GENESIS_HASH = "0" * 64


class AuditLogEntry(Base):
    """
    Append-only, hash-chained log: each entry's `entry_hash` is a SHA-256 of
    its own content plus the previous entry's hash (see app/services/audit.py).
    Tampering with or deleting any row breaks the chain for every entry after
    it, which `GET /admin/audit-log/verify` can detect.
    """

    __tablename__ = "audit_log_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    institution_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("institutions.id"), nullable=True)
    document_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("documents.id"), nullable=True)
    actor_staff_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("staff_users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
