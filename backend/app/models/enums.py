import enum


class StaffRole(str, enum.Enum):
    PREPARER = "preparer"
    APPROVER = "approver"
    ADMINISTRATOR = "administrator"  # institution-level admin
    PLATFORM_ADMIN = "platform_admin"  # runs the whole platform


class InstitutionStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class DocumentStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"  # second-person approved, awaiting final signing/issuance (Phase 5)
    ISSUED = "issued"
    REVOKED = "revoked"
    SUPERSEDED = "superseded"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class PaymentProvider(str, enum.Enum):
    MTN_MOMO = "mtn_momo"
    ORANGE_MONEY = "orange_money"


class PaymentPurpose(str, enum.Enum):
    ISSUANCE_CREDITS = "issuance_credits"