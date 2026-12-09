from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_institution_administrator_only, require_preparer
from app.core.config import settings
from app.db.session import get_db
from app.models.enums import PaymentPurpose, PaymentStatus
from app.models.payment import PaymentTransaction
from app.models.user import StaffUser
from app.schemas.payment import PaymentOut, PurchaseCreditsRequest, PurchaseCreditsResponse
from app.services.audit import record_event
from app.services.payments import get_payment_provider

router = APIRouter(prefix="/institutions/payments", tags=["payments"])


@router.get("", response_model=list[PaymentOut])
def list_payments(
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    stmt = (
        select(PaymentTransaction)
        .where(PaymentTransaction.institution_id == current_staff.institution_id)
        .order_by(PaymentTransaction.created_at.desc())
    )
    return list(db.scalars(stmt))


@router.post("/purchase-credits", response_model=PurchaseCreditsResponse, status_code=201)
def purchase_credits(
    payload: PurchaseCreditsRequest,
    current_staff: StaffUser = Depends(require_institution_administrator_only),
    db: Session = Depends(get_db),
):
    amount_xaf = payload.credits * settings.price_per_credit_xaf

    payment = PaymentTransaction(
        institution_id=current_staff.institution_id,
        initiated_by=current_staff.id,
        provider=payload.provider,
        purpose=PaymentPurpose.ISSUANCE_CREDITS,
        phone_number=payload.phone_number,
        amount_xaf=amount_xaf,
        credits_purchased=payload.credits,
    )

    outcome = get_payment_provider().charge(payload.phone_number, amount_xaf)
    payment.completed_at = datetime.now(timezone.utc)
    if outcome["success"]:
        payment.status = PaymentStatus.SUCCESS
        payment.provider_reference = outcome["provider_reference"]
        current_staff.institution.issuance_credits += payload.credits
    else:
        payment.status = PaymentStatus.FAILED
        payment.failure_reason = outcome["failure_reason"]

    db.add(payment)
    db.add(current_staff.institution)
    db.flush()

    record_event(
        db,
        action="payment.credits_purchase",
        institution_id=current_staff.institution_id,
        actor_staff_id=current_staff.id,
        details={
            "credits": payload.credits,
            "amount_xaf": amount_xaf,
            "status": payment.status.value,
            "provider_reference": payment.provider_reference,
        },
    )
    db.commit()
    db.refresh(payment)
    db.refresh(current_staff.institution)

    return PurchaseCreditsResponse(
        payment=payment, institution_credits_balance=current_staff.institution.issuance_credits
    )
