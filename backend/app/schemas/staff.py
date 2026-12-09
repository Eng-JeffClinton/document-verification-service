from pydantic import BaseModel, EmailStr, field_validator

from app.models.enums import StaffRole
from app.schemas.auth import StaffOut

ASSIGNABLE_ROLES = {StaffRole.PREPARER, StaffRole.APPROVER, StaffRole.ADMINISTRATOR}


class StaffCreateRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: StaffRole

    @field_validator("role")
    @classmethod
    def role_must_be_assignable(cls, value: StaffRole) -> StaffRole:
        if value not in ASSIGNABLE_ROLES:
            raise ValueError("role must be one of: preparer, approver, administrator")
        return value


__all__ = ["StaffCreateRequest", "StaffOut"]
