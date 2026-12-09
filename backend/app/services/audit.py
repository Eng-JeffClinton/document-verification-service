import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import GENESIS_HASH, AuditLogEntry
from app.services.hashing import sha256_hex


def _latest_entry(db: Session) -> AuditLogEntry | None:
    return db.scalar(select(AuditLogEntry).order_by(AuditLogEntry.id.desc()).limit(1))


def _canonical_payload(
    action: str,
    institution_id: str | None,
    document_id: str | None,
    actor_staff_id: str | None,
    details: dict,
    prev_hash: str,
    created_at: datetime,
) -> str:
    """
    Shared by record_event (hashing a fresh, timezone-aware datetime) and
    verify_chain (hashing a datetime read back from SQLite, which silently
    drops tzinfo on round-trip — see PROGRESS.md). Normalizing to a naive
    UTC isoformat here makes both call sites produce an identical string
    for the same instant, regardless of which path it came from.
    """
    if created_at.tzinfo is not None:
        created_at = created_at.astimezone(timezone.utc).replace(tzinfo=None)

    return json.dumps(
        {
            "action": action,
            "institution_id": institution_id,
            "document_id": document_id,
            "actor_staff_id": actor_staff_id,
            "details": details,
            "prev_hash": prev_hash,
            "created_at": created_at.isoformat(),
        },
        sort_keys=True,
        default=str,
    )


def record_event(
    db: Session,
    action: str,
    institution_id: str | None = None,
    document_id: str | None = None,
    actor_staff_id: str | None = None,
    details: dict | None = None,
) -> AuditLogEntry:
    """
    Appends a tamper-evident entry. Does not commit — callers should add this
    to the same transaction as the business-logic change it's recording, so
    the two can never drift apart.
    """
    latest = _latest_entry(db)
    prev_hash = latest.entry_hash if latest else GENESIS_HASH
    created_at = datetime.now(timezone.utc)
    details = details or {}

    canonical = _canonical_payload(
        action, institution_id, document_id, actor_staff_id, details, prev_hash, created_at
    )
    entry_hash = sha256_hex(canonical.encode("utf-8"))

    entry = AuditLogEntry(
        institution_id=institution_id,
        document_id=document_id,
        actor_staff_id=actor_staff_id,
        action=action,
        details=details,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
        created_at=created_at,
    )
    db.add(entry)
    db.flush()
    return entry


def verify_chain(db: Session) -> tuple[bool, int | None]:
    """Recomputes every hash in order. Returns (is_intact, first_broken_entry_id)."""
    entries = list(db.scalars(select(AuditLogEntry).order_by(AuditLogEntry.id.asc())))
    expected_prev = GENESIS_HASH

    for entry in entries:
        canonical = _canonical_payload(
            entry.action,
            entry.institution_id,
            entry.document_id,
            entry.actor_staff_id,
            entry.details,
            entry.prev_hash,
            entry.created_at,
        )
        recomputed = sha256_hex(canonical.encode("utf-8"))

        if entry.prev_hash != expected_prev or recomputed != entry.entry_hash:
            return False, entry.id

        expected_prev = entry.entry_hash

    return True, None
