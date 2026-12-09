import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import InstitutionStatus

if TYPE_CHECKING:
    from app.models.user import StaffUser


class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    official_email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[InstitutionStatus] = mapped_column(
        Enum(InstitutionStatus), default=InstitutionStatus.PENDING, nullable=False
    )

    # Local demo signing identity (stands in for an AWS KMS key + X.509 cert).
    # Generated lazily on first issuance — see app/services/signing.py.
    signing_key_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    signing_cert_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Spent one-per-issuance; topped up via Mobile Money (demonstration mode —
    # see app/services/payments.py). Granted free on approval so a newly
    # approved institution can start issuing immediately.
    issuance_credits: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    staff: Mapped[list["StaffUser"]] = relationship(back_populates="institution")