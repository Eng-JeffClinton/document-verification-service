from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_institution_administrator_only, require_preparer
from app.core.security import generate_api_key, hash_password
from app.db.session import get_db
from app.models.api_key import ApiKey
from app.models.user import StaffUser
from app.schemas.api_key import ApiKeyCreateRequest, ApiKeyCreateResponse, ApiKeyOut
from app.services.audit import record_event

router = APIRouter(prefix="/institutions/api-keys", tags=["api-keys"])


@router.get("", response_model=list[ApiKeyOut])
def list_api_keys(
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    stmt = select(ApiKey).where(ApiKey.institution_id == current_staff.institution_id)
    return list(db.scalars(stmt))


@router.post("", response_model=ApiKeyCreateResponse, status_code=201)
def create_api_key(
    payload: ApiKeyCreateRequest,
    current_staff: StaffUser = Depends(require_institution_administrator_only),
    db: Session = Depends(get_db),
):
    raw_key, prefix = generate_api_key()
    api_key = ApiKey(
        institution_id=current_staff.institution_id,
        label=payload.label,
        key_prefix=prefix,
        hashed_key=hash_password(raw_key),
        created_by=current_staff.id,
    )
    db.add(api_key)
    db.flush()
    record_event(
        db,
        action="api_key.created",
        institution_id=current_staff.institution_id,
        actor_staff_id=current_staff.id,
        details={"api_key_id": api_key.id, "label": payload.label},
    )
    db.commit()
    db.refresh(api_key)
    return ApiKeyCreateResponse(api_key=api_key, raw_key=raw_key)


@router.post("/{api_key_id}/revoke", response_model=ApiKeyOut)
def revoke_api_key(
    api_key_id: str,
    current_staff: StaffUser = Depends(require_institution_administrator_only),
    db: Session = Depends(get_db),
):
    api_key = db.get(ApiKey, api_key_id)
    if api_key is None or api_key.institution_id != current_staff.institution_id:
        raise HTTPException(status_code=404, detail="API key not found")

    api_key.revoked_at = datetime.now(timezone.utc)
    db.add(api_key)
    record_event(
        db,
        action="api_key.revoked",
        institution_id=current_staff.institution_id,
        actor_staff_id=current_staff.id,
        details={"api_key_id": api_key.id},
    )
    db.commit()
    db.refresh(api_key)
    return api_key
