from pydantic import BaseModel, EmailStr

from app.models.enums import InstitutionStatus, StaffRole


class RegisterInstitutionRequest(BaseModel):
    institution_name: str
    official_email: EmailStr
    logo_url: str | None = None
    admin_full_name: str
    admin_email: EmailStr
    admin_password: str


class InstitutionOut(BaseModel):
    id: str
    name: str
    official_email: str
    logo_url: str | None
    status: InstitutionStatus
    issuance_credits: int

    model_config = {"from_attributes": True}


class StaffOut(BaseModel):
    id: str
    full_name: str
    email: str
    role: StaffRole
    institution_id: str | None
    is_active: bool
    totp_enabled: bool

    model_config = {"from_attributes": True}


class RegisterInstitutionResponse(BaseModel):
    institution: InstitutionOut
    admin: StaffOut


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    staff: StaffOut


class TwoFASetupResponse(BaseModel):
    secret: str
    provisioning_uri: str


class TwoFAConfirmRequest(BaseModel):
    code: str
