"""
API-key-authenticated endpoints for school-system integration (the proposal's
"REST APIs ... for integration with existing school systems"). Deliberately
narrow: an external system can create draft documents and check their
status, but every document, whether API-sourced or not, still goes through
the normal staff submit, second-person-approve, then issue workflow before
it is ever signed. API keys cannot sign or issue documents themselves.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_api_key_context
from app.api.routes.documents import _get_owned_template, _require_approved_institution
from app.db.session import get_db
from app.models.api_key import ApiKey
from app.models.document import Document
from app.models.enums import DocumentStatus
from app.models.institution import Institution
from app.schemas.document import DocumentCreateRequest, DocumentOut
from app.services.audit import record_event

router = APIRouter(prefix="/v1", tags=["integration-api"])


@router.post("/documents", response_model=DocumentOut, status_code=201)
def create_document_via_api(
    payload: DocumentCreateRequest,
    context: tuple[Institution, ApiKey] = Depends(get_api_key_context),
    db: Session = Depends(get_db),
):
    institution, api_key = context

    _require_approved_institution(institution.id, db)
    _get_owned_template(payload.template_id, institution.id, db)

    document = Document(
        institution_id=institution.id,
        template_id=payload.template_id,
        data=payload.data,
        status=DocumentStatus.DRAFT,
        prepared_by=None,
        created_via_api_key_id=api_key.id,
    )
    db.add(document)
    db.flush()
    record_event(
        db,
        action="document.created_via_api",
        institution_id=institution.id,
        document_id=document.id,
        details={"api_key_id": api_key.id},
    )
    db.commit()
    db.refresh(document)
    return document


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document_via_api(
    document_id: str,
    context: tuple[Institution, ApiKey] = Depends(get_api_key_context),
    db: Session = Depends(get_db),
):
    institution, _api_key = context
    document = db.get(Document, document_id)
    if document is None or document.institution_id != institution.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return document
