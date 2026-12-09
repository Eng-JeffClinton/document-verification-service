from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_staff, require_platform_admin
from app.core.config import settings
from app.db.session import get_db
from app.models.enums import InstitutionStatus
from app.models.institution import Institution
from app.models.user import StaffUser
from app.schemas.auth import InstitutionOut
from app.services.audit import record_event

router = APIRouter(prefix="/institutions", tags=["institutions"])


@router.get("/me", response_model=InstitutionOut)
def my_institution(current_staff: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    if current_staff.institution_id is None:
        raise HTTPException(status_code=404, detail="This account is not attached to an institution")
    institution = db.get(Institution, current_staff.institution_id)
    if institution is None:
        raise HTTPException(status_code=404, detail="Institution not found")
    return institution


@router.get("", response_model=list[InstitutionOut])
def list_institutions(
    status_filter: InstitutionStatus | None = None,
    _: StaffUser = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    stmt = select(Institution)
    if status_filter is not None:
        stmt = stmt.where(Institution.status == status_filter)
    return list(db.scalars(stmt))


@router.post("/{institution_id}/approve", response_model=InstitutionOut)
def approve_institution(
    institution_id: str,
    current_staff: StaffUser = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    institution = db.get(Institution, institution_id)
    if institution is None:
        raise HTTPException(status_code=404, detail="Institution not found")
    institution.status = InstitutionStatus.APPROVED
    institution.issuance_credits += settings.free_credits_on_institution_approval
    db.add(institution)
    record_event(
        db,
        action="institution.approved",
        institution_id=institution.id,
        actor_staff_id=current_staff.id,
        details={"free_credits_granted": settings.free_credits_on_institution_approval},
    )
    db.commit()
    db.refresh(institution)
    return institution


@router.post("/{institution_id}/reject", response_model=InstitutionOut)
def reject_institution(
    institution_id: str,
    current_staff: StaffUser = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    institution = db.get(Institution, institution_id)
    if institution is None:
        raise HTTPException(status_code=404, detail="Institution not found")
    institution.status = InstitutionStatus.REJECTED
    db.add(institution)
    record_event(
        db,
        action="institution.rejected",
        institution_id=institution.id,
        actor_staff_id=current_staff.id,
    )
    db.commit()
    db.refresh(institution)
    return institution


@router.post("/{institution_id}/suspend", response_model=InstitutionOut)
def suspend_institution(
    institution_id: str,
    current_staff: StaffUser = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    institution = db.get(Institution, institution_id)
    if institution is None:
        raise HTTPException(status_code=404, detail="Institution not found")
    institution.status = InstitutionStatus.SUSPENDED
    db.add(institution)
    record_event(
        db,
        action="institution.suspended",
        institution_id=institution.id,
        actor_staff_id=current_staff.id,
    )
    db.commit()
    db.refresh(institution)
    return institution
