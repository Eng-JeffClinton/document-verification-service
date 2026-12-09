"""
Public verification: no account required, matching the proposal's requirement
that anyone can check a document by QR, short code, or file hash. Only
documents that have actually been issued (or later revoked/superseded) are
ever visible here — drafts, pending-approval, and approved-but-not-yet-issued
documents are invisible to the outside world.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.document import Document
from app.models.enums import DocumentStatus
from app.models.institution import Institution
from app.models.template import DocumentTemplate
from app.schemas.verification import HashCheckRequest, ReportSuspiciousRequest, VerificationResponse
from app.services.audit import record_event
from app.services.blockchain import get_chain_proof
from app.services.signing import check_signature_intact
from app.services.storage import get_document_storage

router = APIRouter(prefix="/verify", tags=["public-verification"])

PUBLICLY_VISIBLE_STATUSES = {DocumentStatus.ISSUED, DocumentStatus.REVOKED, DocumentStatus.SUPERSEDED}
_RESULT_BY_STATUS = {
    DocumentStatus.ISSUED: "valid",
    DocumentStatus.REVOKED: "revoked",
    DocumentStatus.SUPERSEDED: "superseded",
}


def _not_found() -> VerificationResponse:
    return VerificationResponse(result="not_found")


def _build_response(document: Document, db: Session) -> VerificationResponse:
    if document.status not in PUBLICLY_VISIBLE_STATUSES:
        return _not_found()

    institution = db.get(Institution, document.institution_id)
    template = db.get(DocumentTemplate, document.template_id)

    signature_intact = None
    if document.pdf_path:
        try:
            pdf_bytes = get_document_storage().read(document.pdf_path)
            signature_intact = check_signature_intact(pdf_bytes)
        except FileNotFoundError:
            signature_intact = None

    blockchain_proof = dict(get_chain_proof(document.sha256_hash)) if document.sha256_hash else None

    return VerificationResponse(
        result=_RESULT_BY_STATUS[document.status],
        document_id=document.id,
        institution_name=institution.name if institution else None,
        document_type=template.name if template else None,
        holder_data=document.data,
        short_code=document.short_code,
        sha256_hash=document.sha256_hash,
        issued_at=document.issued_at,
        revoked_at=document.revoked_at,
        revoke_reason=document.revoke_reason,
        superseded_by_id=document.superseded_by_id,
        signature_intact=signature_intact,
        blockchain_proof=blockchain_proof,
    )


@router.get("/by-code/{short_code}", response_model=VerificationResponse)
def verify_by_short_code(short_code: str, db: Session = Depends(get_db)):
    document = db.scalar(select(Document).where(Document.short_code == short_code.strip().upper()))
    if document is None:
        return _not_found()
    return _build_response(document, db)


@router.post("/by-hash", response_model=VerificationResponse)
def verify_by_file_hash(payload: HashCheckRequest, db: Session = Depends(get_db)):
    document = db.scalar(select(Document).where(Document.sha256_hash == payload.sha256_hash.strip().lower()))
    if document is None:
        return _not_found()
    return _build_response(document, db)


@router.post("/report-suspicious", status_code=202)
def report_suspicious(payload: ReportSuspiciousRequest, db: Session = Depends(get_db)):
    document = None
    if payload.document_id:
        document = db.get(Document, payload.document_id)
    elif payload.short_code:
        document = db.scalar(select(Document).where(Document.short_code == payload.short_code.strip().upper()))

    record_event(
        db,
        action="document.suspicious_report",
        institution_id=document.institution_id if document else None,
        document_id=document.id if document else None,
        details={"message": payload.message, "short_code": payload.short_code},
    )
    db.commit()
    return {"status": "received"}


@router.get("/{document_id}", response_model=VerificationResponse)
def verify_by_qr(document_id: str, code: str | None = None, db: Session = Depends(get_db)):
    """This is the exact shape the QR code on each document encodes."""
    document = db.get(Document, document_id)
    if document is None:
        return _not_found()
    if code and document.short_code and code.strip().upper() != document.short_code:
        return _not_found()
    return _build_response(document, db)
