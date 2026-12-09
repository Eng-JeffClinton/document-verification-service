"""
Delivers signed webhook events to institutions' registered URLs. Signing
follows the common HMAC-SHA256-over-raw-body convention (GitHub, Stripe):
the receiver recomputes the same HMAC over the exact bytes received and
compares it to the `X-Signature-256` header to confirm the payload came from
us and wasn't altered in transit.

Delivery is synchronous and best-effort for now — a slow or unreachable
endpoint only costs a few seconds on the triggering request, it never fails
it. Moving this to a queued background worker (the proposal's SQS/background
worker pattern, same as blockchain anchoring) is the natural next step if
issuance volume ever makes that latency noticeable.
"""

import hashlib
import hmac
import json
import logging

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.webhook import WebhookSubscription

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5


def deliver_event(db: Session, institution_id: str, event_type: str, data: dict) -> None:
    subscriptions = db.scalars(
        select(WebhookSubscription).where(
            WebhookSubscription.institution_id == institution_id,
            WebhookSubscription.is_active.is_(True),
        )
    )

    body = json.dumps({"event": event_type, "data": data}, default=str, sort_keys=True).encode("utf-8")

    for subscription in subscriptions:
        signature = hmac.new(subscription.secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        try:
            requests.post(
                subscription.url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "X-Signature-256": f"sha256={signature}",
                    "X-Event-Type": event_type,
                },
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            logger.warning("Webhook delivery to %s failed: %s", subscription.url, exc)
