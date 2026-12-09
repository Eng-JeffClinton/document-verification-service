from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import StaffRole
from app.models.user import StaffUser

bearer_scheme = HTTPBearer()


def get_current_staff(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> StaffUser:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(credentials.credentials)
    except PyJWTError:
        raise credentials_error

    staff_id = payload.get("sub")
    if staff_id is None:
        raise credentials_error

    staff = db.get(StaffUser, staff_id)
    if staff is None or not staff.is_active:
        raise credentials_error

    return staff


def require_roles(*allowed_roles: StaffRole):
    def dependency(current_staff: StaffUser = Depends(get_current_staff)) -> StaffUser:
        if current_staff.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return current_staff

    return dependency


require_platform_admin = require_roles(StaffRole.PLATFORM_ADMIN)
require_institution_admin = require_roles(StaffRole.ADMINISTRATOR, StaffRole.PLATFORM_ADMIN)
require_institution_administrator_only = require_roles(StaffRole.ADMINISTRATOR)
require_approver = require_roles(StaffRole.APPROVER, StaffRole.ADMINISTRATOR, StaffRole.PLATFORM_ADMIN)
require_preparer = require_roles(
    StaffRole.PREPARER, StaffRole.APPROVER, StaffRole.ADMINISTRATOR, StaffRole.PLATFORM_ADMIN
)
