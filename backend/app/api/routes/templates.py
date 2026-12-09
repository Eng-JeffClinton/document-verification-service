from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_preparer
from app.db.session import get_db
from app.models.template import DocumentTemplate
from app.models.user import StaffUser
from app.schemas.template import TemplateCreateRequest, TemplateOut, TemplateUpdateRequest

router = APIRouter(prefix="/templates", tags=["templates"])


def _get_owned_template(template_id: str, current_staff: StaffUser, db: Session) -> DocumentTemplate:
    template = db.get(DocumentTemplate, template_id)
    if template is None or template.institution_id != current_staff.institution_id:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.get("", response_model=list[TemplateOut])
def list_templates(
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    stmt = select(DocumentTemplate).where(DocumentTemplate.institution_id == current_staff.institution_id)
    return list(db.scalars(stmt))


@router.post("", response_model=TemplateOut, status_code=201)
def create_template(
    payload: TemplateCreateRequest,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    template = DocumentTemplate(
        institution_id=current_staff.institution_id,
        name=payload.name,
        description=payload.description,
        layout=payload.layout,
        created_by=current_staff.id,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@router.get("/{template_id}", response_model=TemplateOut)
def get_template(
    template_id: str,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    return _get_owned_template(template_id, current_staff, db)


@router.patch("/{template_id}", response_model=TemplateOut)
def update_template(
    template_id: str,
    payload: TemplateUpdateRequest,
    current_staff: StaffUser = Depends(require_preparer),
    db: Session = Depends(get_db),
):
    template = _get_owned_template(template_id, current_staff, db)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(template, field, value)
    db.add(template)
    db.commit()
    db.refresh(template)
    return template
