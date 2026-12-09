import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_institution_administrator_only, require_preparer
from app.db.session import get_db
from app.models.user import StaffUser
from app.models.webhook import WebhookSubscription
from app.schemas.webhook import WebhookCreateRequest, WebhookCreateResponse, WebhookOut
from app.services.audit import record_event

router = APIRouter(prefix="/institutions/webhooks", tags=["webhooks"])


@router.get("", response_model=list[WebhookOut])
def list_webhooks(
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    stmt = select(WebhookSubscription).where(WebhookSubscription.institution_id == current_staff.institution_id)
    return list(db.scalars(stmt))


@router.post("", response_model=WebhookCreateResponse, status_code=201)
def create_webhook(
    payload: WebhookCreateRequest,
    current_staff: StaffUser = Depends(require_institution_administrator_only),
    db: Session = Depends(get_db),
):
    secret = secrets.token_hex(32)
    webhook = WebhookSubscription(
        institution_id=current_staff.institution_id,
        url=str(payload.url),
        secret=secret,
        created_by=current_staff.id,
    )
    db.add(webhook)
    db.flush()
    record_event(
        db,
        action="webhook.created",
        institution_id=current_staff.institution_id,
        actor_staff_id=current_staff.id,
        details={"webhook_id": webhook.id, "url": webhook.url},
    )
    db.commit()
    db.refresh(webhook)
    return WebhookCreateResponse(webhook=webhook, secret=secret)


@router.post("/{webhook_id}/deactivate", response_model=WebhookOut)
def deactivate_webhook(
    webhook_id: str,
    current_staff: StaffUser = Depends(require_institution_administrator_only),
    db: Session = Depends(get_db),
):
    webhook = db.get(WebhookSubscription, webhook_id)
    if webhook is None or webhook.institution_id != current_staff.institution_id:
        raise HTTPException(status_code=404, detail="Webhook not found")

    webhook.is_active = False
    db.add(webhook)
    record_event(
        db,
        action="webhook.deactivated",
        institution_id=current_staff.institution_id,
        actor_staff_id=current_staff.id,
        details={"webhook_id": webhook.id},
    )
    db.commit()
    db.refresh(webhook)
    return webhook
