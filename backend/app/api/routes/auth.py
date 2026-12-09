import pyotp
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_staff
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.enums import InstitutionStatus, StaffRole
from app.models.institution import Institution
from app.models.user import StaffUser
from app.schemas.auth import (
    LoginRequest,
    RegisterInstitutionRequest,
    RegisterInstitutionResponse,
    StaffOut,
    TokenResponse,
    TwoFAConfirmRequest,
    TwoFASetupResponse,
)
from app.services.audit import record_event

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register-institution", response_model=RegisterInstitutionResponse, status_code=status.HTTP_201_CREATED)
def register_institution(payload: RegisterInstitutionRequest, db: Session = Depends(get_db)):
    existing_institution = db.scalar(
        select(Institution).where(Institution.official_email == payload.official_email)
    )
    if existing_institution:
        raise HTTPException(status_code=400, detail="An institution with this official email already exists")

    existing_staff = db.scalar(select(StaffUser).where(StaffUser.email == payload.admin_email))
    if existing_staff:
        raise HTTPException(status_code=400, detail="This admin email is already in use")

    institution = Institution(
        name=payload.institution_name,
        official_email=payload.official_email,
        logo_url=payload.logo_url,
        status=InstitutionStatus.PENDING,
    )
    db.add(institution)
    db.flush()  # assigns institution.id without committing yet

    admin = StaffUser(
        institution_id=institution.id,
        full_name=payload.admin_full_name,
        email=payload.admin_email,
        hashed_password=hash_password(payload.admin_password),
        role=StaffRole.ADMINISTRATOR,
    )
    db.add(admin)
    db.flush()
    record_event(
        db,
        action="institution.registered",
        institution_id=institution.id,
        actor_staff_id=admin.id,
        details={"institution_name": institution.name},
    )
    db.commit()
    db.refresh(institution)
    db.refresh(admin)

    return RegisterInstitutionResponse(institution=institution, admin=admin)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    unauthorized = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    staff = db.scalar(select(StaffUser).where(StaffUser.email == payload.email))
    if staff is None or not staff.is_active:
        raise unauthorized
    if not verify_password(payload.password, staff.hashed_password):
        raise unauthorized

    if staff.totp_enabled:
        if not payload.totp_code:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="TOTP code required")
        totp = pyotp.TOTP(staff.totp_secret)
        if not totp.verify(payload.totp_code, valid_window=1):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid TOTP code")

    token = create_access_token(
        subject=staff.id,
        extra_claims={"role": staff.role.value, "institution_id": staff.institution_id},
    )
    return TokenResponse(access_token=token, staff=staff)


@router.get("/me", response_model=StaffOut)
def read_current_staff(current_staff: StaffUser = Depends(get_current_staff)):
    return current_staff


@router.post("/2fa/setup", response_model=TwoFASetupResponse)
def setup_two_factor(
    current_staff: StaffUser = Depends(get_current_staff),
    db: Session = Depends(get_db),
):
    secret = pyotp.random_base32()
    current_staff.totp_secret = secret
    current_staff.totp_enabled = False  # not active until confirmed
    db.add(current_staff)
    db.commit()

    uri = pyotp.TOTP(secret).provisioning_uri(
        name=current_staff.email, issuer_name="Document Verification Service"
    )
    return TwoFASetupResponse(secret=secret, provisioning_uri=uri)


@router.post("/2fa/confirm", response_model=StaffOut)
def confirm_two_factor(
    payload: TwoFAConfirmRequest,
    current_staff: StaffUser = Depends(get_current_staff),
    db: Session = Depends(get_db),
):
    if not current_staff.totp_secret:
        raise HTTPException(status_code=400, detail="Call /auth/2fa/setup first")

    totp = pyotp.TOTP(current_staff.totp_secret)
    if not totp.verify(payload.code, valid_window=1):
        raise HTTPException(status_code=400, detail="Invalid code")

    current_staff.totp_enabled = True
    db.add(current_staff)
    db.commit()
    db.refresh(current_staff)
    return current_staff
