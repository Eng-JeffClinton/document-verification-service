from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_staff, require_institution_administrator_only, require_preparer
from app.core.security import hash_password
from app.db.session import get_db
from app.models.user import StaffUser
from app.schemas.auth import StaffOut
from app.schemas.staff import StaffCreateRequest
from app.services.audit import record_event

router = APIRouter(prefix="/institutions/staff", tags=["staff"])


@router.get("", response_model=list[StaffOut])
def list_staff(
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    stmt = select(StaffUser).where(StaffUser.institution_id == current_staff.institution_id)
    return list(db.scalars(stmt))


@router.post("", response_model=StaffOut, status_code=201)
def create_staff(
    payload: StaffCreateRequest,
    current_staff: StaffUser = Depends(require_institution_administrator_only),
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(StaffUser).where(StaffUser.email == payload.email))
    if existing:
        raise HTTPException(status_code=400, detail="This email is already in use")

    staff = StaffUser(
        institution_id=current_staff.institution_id,
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(staff)
    db.flush()
    record_event(
        db,
        action="staff.created",
        institution_id=current_staff.institution_id,
        actor_staff_id=current_staff.id,
        details={"new_staff_id": staff.id, "role": payload.role.value},
    )
    db.commit()
    db.refresh(staff)
    return staff


@router.post("/{staff_id}/deactivate", response_model=StaffOut)
def deactivate_staff(
    staff_id: str,
    current_staff: StaffUser = Depends(require_institution_administrator_only),
    db: Session = Depends(get_db),
):
    if staff_id == current_staff.id:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")

    staff = db.get(StaffUser, staff_id)
    if staff is None or staff.institution_id != current_staff.institution_id:
        raise HTTPException(status_code=404, detail="Staff member not found")

    staff.is_active = False
    db.add(staff)
    record_event(
        db,
        action="staff.deactivated",
        institution_id=current_staff.institution_id,
        actor_staff_id=current_staff.id,
        details={"deactivated_staff_id": staff.id},
    )
    db.commit()
    db.refresh(staff)
    return staff
