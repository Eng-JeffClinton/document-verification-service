import csv
import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_staff, require_approver, require_preparer
from app.db.session import get_db
from app.models.document import Document
from app.models.enums import DocumentStatus, InstitutionStatus
from app.models.institution import Institution
from app.models.template import DocumentTemplate
from app.models.user import StaffUser
from app.schemas.document import (
    BulkImportResult,
    DocumentCreateRequest,
    DocumentOut,
    DocumentRejectRequest,
    DocumentReplaceRequest,
    DocumentRevokeRequest,
)
from app.services.audit import record_event
from app.services.blockchain import anchor_document_hash, revoke_document_hash
from app.services.issuance import issue_document
from app.services.storage import get_document_storage
from app.services.webhooks import deliver_event

router = APIRouter(prefix="/documents", tags=["documents"])


def _get_owned_document(document_id: str, institution_id: str, db: Session) -> Document:
    document = db.get(Document, document_id)
    if document is None or document.institution_id != institution_id:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


def _require_approved_institution(institution_id: str, db: Session) -> None:
    institution = db.get(Institution, institution_id)
    if institution is None or institution.status != InstitutionStatus.APPROVED:
        raise HTTPException(
            status_code=403,
            detail="Your institution must be approved by the platform administrator before preparing documents",
        )


def _get_owned_template(template_id: str, institution_id: str, db: Session) -> DocumentTemplate:
    template = db.get(DocumentTemplate, template_id)
    if template is None or template.institution_id != institution_id:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.get("", response_model=list[DocumentOut])
def list_documents(
    status_filter: DocumentStatus | None = None,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    stmt = select(Document).where(Document.institution_id == current_staff.institution_id)
    if status_filter is not None:
        stmt = stmt.where(Document.status == status_filter)
    return list(db.scalars(stmt))


@router.post("", response_model=DocumentOut, status_code=201)
def create_document(
    payload: DocumentCreateRequest,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    _require_approved_institution(current_staff.institution_id, db)
    _get_owned_template(payload.template_id, current_staff.institution_id, db)

    document = Document(
        institution_id=current_staff.institution_id,
        template_id=payload.template_id,
        data=payload.data,
        status=DocumentStatus.DRAFT,
        prepared_by=current_staff.id,
    )
    db.add(document)
    db.flush()
    record_event(
        db,
        action="document.created",
        institution_id=current_staff.institution_id,
        document_id=document.id,
        actor_staff_id=current_staff.id,
    )
    db.commit()
    db.refresh(document)
    return document


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: str,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    return _get_owned_document(document_id, current_staff.institution_id, db)


@router.post("/{document_id}/submit", response_model=DocumentOut)
def submit_document(
    document_id: str,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(document_id, current_staff.institution_id, db)
    if document.status != DocumentStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Only draft documents can be submitted for approval")

    document.status = DocumentStatus.PENDING_APPROVAL
    db.add(document)
    record_event(
        db,
        action="document.submitted",
        institution_id=current_staff.institution_id,
        document_id=document.id,
        actor_staff_id=current_staff.id,
    )
    db.commit()
    db.refresh(document)
    return document


@router.post("/{document_id}/approve", response_model=DocumentOut)
def approve_document(
    document_id: str,
    current_staff: StaffUser = Depends(require_approver),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(document_id, current_staff.institution_id, db)
    if document.status != DocumentStatus.PENDING_APPROVAL:
        raise HTTPException(status_code=400, detail="Only documents pending approval can be approved")
    if document.prepared_by == current_staff.id:
        raise HTTPException(
            status_code=400,
            detail="A second staff member must approve this document — the preparer cannot approve their own work",
        )

    document.status = DocumentStatus.APPROVED
    document.approved_by = current_staff.id
    document.review_note = None
    db.add(document)
    record_event(
        db,
        action="document.approved",
        institution_id=current_staff.institution_id,
        document_id=document.id,
        actor_staff_id=current_staff.id,
    )
    db.commit()
    db.refresh(document)
    return document


@router.post("/{document_id}/reject", response_model=DocumentOut)
def reject_document(
    document_id: str,
    payload: DocumentRejectRequest,
    current_staff: StaffUser = Depends(require_approver),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(document_id, current_staff.institution_id, db)
    if document.status != DocumentStatus.PENDING_APPROVAL:
        raise HTTPException(status_code=400, detail="Only documents pending approval can be rejected")

    document.status = DocumentStatus.DRAFT
    document.review_note = payload.note
    db.add(document)
    record_event(
        db,
        action="document.rejected",
        institution_id=current_staff.institution_id,
        document_id=document.id,
        actor_staff_id=current_staff.id,
        details={"note": payload.note},
    )
    db.commit()
    db.refresh(document)
    return document


@router.post("/bulk-import", response_model=BulkImportResult)
def bulk_import_documents(
    template_id: str = Form(...),
    file: UploadFile = File(...),
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    _require_approved_institution(current_staff.institution_id, db)
    _get_owned_template(template_id, current_staff.institution_id, db)

    raw = file.file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))

    created = 0
    errors: list[str] = []
    for row_number, row in enumerate(reader, start=2):  # row 1 is the header
        try:
            data = {key: value for key, value in row.items() if key}
            document = Document(
                institution_id=current_staff.institution_id,
                template_id=template_id,
                data=data,
                status=DocumentStatus.DRAFT,
                prepared_by=current_staff.id,
            )
            db.add(document)
            created += 1
        except Exception as exc:  # defensive: keep importing the rest of the rows
            errors.append(f"Row {row_number}: {exc}")

    db.commit()
    return BulkImportResult(created=created, errors=errors)


@router.post("/{document_id}/issue", response_model=DocumentOut)
def issue_document_endpoint(
    document_id: str,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(document_id, current_staff.institution_id, db)
    if document.status != DocumentStatus.APPROVED:
        raise HTTPException(
            status_code=400, detail="Only second-person-approved documents can be issued"
        )

    template = db.get(DocumentTemplate, document.template_id)
    institution = db.get(Institution, document.institution_id)

    if institution.issuance_credits < 1:
        raise HTTPException(
            status_code=402,
            detail="No issuance credits remaining — purchase more via POST /institutions/payments/purchase-credits",
        )

    result = issue_document(db, document, template, institution)
    institution.issuance_credits -= 1

    document.short_code = result.short_code
    document.sha256_hash = result.sha256_hash
    document.pdf_path = result.pdf_path
    document.status = DocumentStatus.ISSUED
    document.issued_at = datetime.now(timezone.utc)

    # Best-effort: anchoring failure never blocks issuance — the database
    # stays the source of truth (see app/services/blockchain.py docstring).
    anchor_result = anchor_document_hash(document.sha256_hash)
    if anchor_result["success"]:
        document.blockchain_tx_hash = anchor_result["tx_hash"]
        document.blockchain_block_number = anchor_result["block_number"]

    db.add(institution)  # may have just been assigned a signing identity
    db.add(document)
    record_event(
        db,
        action="document.issued",
        institution_id=current_staff.institution_id,
        document_id=document.id,
        actor_staff_id=current_staff.id,
        details={
            "short_code": document.short_code,
            "sha256_hash": document.sha256_hash,
            "blockchain_anchored": anchor_result["success"],
            "blockchain_tx_hash": anchor_result["tx_hash"],
            "blockchain_error": anchor_result["error"],
        },
    )

    # If this document is replacing an earlier one, link forward to the
    # replacement. Only flip status to "superseded" if the original was still
    # issued — a revoked original stays revoked (a stronger, final signal)
    # but still points verifiers to the corrected version.
    if document.replaces_document_id:
        original = db.get(Document, document.replaces_document_id)
        if original is not None:
            original.superseded_by_id = document.id
            if original.status == DocumentStatus.ISSUED:
                original.status = DocumentStatus.SUPERSEDED
            db.add(original)
            record_event(
                db,
                action="document.superseded",
                institution_id=current_staff.institution_id,
                document_id=original.id,
                actor_staff_id=current_staff.id,
                details={"superseded_by_id": document.id, "original_status": original.status.value},
            )

    db.commit()
    db.refresh(document)

    deliver_event(
        db,
        institution_id=document.institution_id,
        event_type="document.issued",
        data={
            "document_id": document.id,
            "short_code": document.short_code,
            "sha256_hash": document.sha256_hash,
            "status": document.status.value,
            "issued_at": document.issued_at,
        },
    )
    return document


@router.get("/{document_id}/download")
def download_document(
    document_id: str,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(document_id, current_staff.institution_id, db)
    if document.status != DocumentStatus.ISSUED or not document.pdf_path:
        raise HTTPException(status_code=400, detail="This document has not been issued yet")

    content = get_document_storage().read(document.pdf_path)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{document.id}.pdf"'},
    )


@router.post("/{document_id}/revoke", response_model=DocumentOut)
def revoke_document(
    document_id: str,
    payload: DocumentRevokeRequest,
    current_staff: StaffUser = Depends(require_approver),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(document_id, current_staff.institution_id, db)
    if document.status != DocumentStatus.ISSUED:
        raise HTTPException(status_code=400, detail="Only issued documents can be revoked")

    document.status = DocumentStatus.REVOKED
    document.revoked_at = datetime.now(timezone.utc)
    document.revoke_reason = payload.reason

    revoke_result = revoke_document_hash(document.sha256_hash) if document.sha256_hash else None
    if revoke_result and revoke_result["success"]:
        document.blockchain_revoke_tx_hash = revoke_result["tx_hash"]

    db.add(document)
    record_event(
        db,
        action="document.revoked",
        institution_id=current_staff.institution_id,
        document_id=document.id,
        actor_staff_id=current_staff.id,
        details={
            "reason": payload.reason,
            "blockchain_anchored": bool(revoke_result and revoke_result["success"]),
            "blockchain_tx_hash": revoke_result["tx_hash"] if revoke_result else None,
        },
    )
    db.commit()
    db.refresh(document)

    deliver_event(
        db,
        institution_id=document.institution_id,
        event_type="document.revoked",
        data={"document_id": document.id, "reason": document.revoke_reason, "revoked_at": document.revoked_at},
    )
    return document


@router.post("/{document_id}/replace", response_model=DocumentOut, status_code=201)
def replace_document(
    document_id: str,
    payload: DocumentReplaceRequest,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    """
    Starts a correction: creates a new draft carrying the fixed data. The
    original is only marked superseded once this replacement is itself
    issued (see the issue endpoint above) — never leaving a window where the
    old document is superseded but no valid replacement exists yet.
    """
    original = _get_owned_document(document_id, current_staff.institution_id, db)
    if original.status not in (DocumentStatus.ISSUED, DocumentStatus.REVOKED):
        raise HTTPException(
            status_code=400, detail="Only issued or revoked documents can be replaced"
        )

    replacement = Document(
        institution_id=current_staff.institution_id,
        template_id=original.template_id,
        data=payload.data,
        status=DocumentStatus.DRAFT,
        prepared_by=current_staff.id,
        replaces_document_id=original.id,
    )
    db.add(replacement)
    db.flush()
    record_event(
        db,
        action="document.replacement_started",
        institution_id=current_staff.institution_id,
        document_id=replacement.id,
        actor_staff_id=current_staff.id,
        details={"replaces_document_id": original.id},
    )
    db.commit()
    db.refresh(replacement)
    return replacement
