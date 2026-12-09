from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_platform_admin, require_preparer
from app.db.session import get_db
from app.models.audit_log import AuditLogEntry
from app.models.user import StaffUser
from app.schemas.audit import AuditLogEntryOut, ChainVerificationResult
from app.services.audit import verify_chain

router = APIRouter(tags=["audit-log"])


@router.get("/institutions/audit-log", response_model=list[AuditLogEntryOut])
def institution_audit_log(
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    stmt = (
        select(AuditLogEntry)
        .where(AuditLogEntry.institution_id == current_staff.institution_id)
        .order_by(AuditLogEntry.id.desc())
        .limit(200)
    )
    return list(db.scalars(stmt))


@router.get("/admin/audit-log", response_model=list[AuditLogEntryOut])
def platform_audit_log(
    institution_id: str | None = None,
    _: StaffUser = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLogEntry).order_by(AuditLogEntry.id.desc()).limit(500)
    if institution_id is not None:
        stmt = stmt.where(AuditLogEntry.institution_id == institution_id)
    return list(db.scalars(stmt))


@router.get("/admin/audit-log/verify-chain", response_model=ChainVerificationResult)
def verify_audit_chain(
    _: StaffUser = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    intact, broken_at = verify_chain(db)
    total = db.scalar(select(func.count()).select_from(AuditLogEntry)) or 0
    return ChainVerificationResult(intact=intact, broken_at_entry_id=broken_at, entries_checked=total)
