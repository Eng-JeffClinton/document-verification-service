"""
Orchestrates the final issuance step: build the PDF from the template + data,
sign it, hash the signed bytes, and store the file. Kept separate from the
API route so the same pipeline can be reused later (e.g. a background worker
if issuance volume ever needs to move off the request/response cycle).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.document import Document
from app.models.institution import Institution
from app.models.template import DocumentTemplate
from app.services.hashing import sha256_hex
from app.services.pdf_builder import build_unsigned_pdf
from app.services.qrcode_gen import generate_short_code
from app.services.signing import ensure_institution_signing_identity, sign_pdf_bytes
from app.services.storage import get_document_storage


def _unique_short_code(db: Session) -> str:
    for _ in range(10):
        code = generate_short_code()
        if db.scalar(select(Document).where(Document.short_code == code)) is None:
            return code
    raise RuntimeError("Could not generate a unique short code after 10 attempts")


class IssuanceResult:
    def __init__(self, short_code: str, sha256_hash: str, pdf_path: str):
        self.short_code = short_code
        self.sha256_hash = sha256_hash
        self.pdf_path = pdf_path


def issue_document(db: Session, document: Document, template: DocumentTemplate, institution: Institution) -> IssuanceResult:
    short_code = _unique_short_code(db)
    verification_url = f"{settings.public_verify_base_url}/{document.id}?code={short_code}"

    unsigned_pdf = build_unsigned_pdf(
        template=template,
        document=document,
        institution_name=institution.name,
        verification_url=verification_url,
    )

    key_path, cert_path = ensure_institution_signing_identity(institution)
    signed_pdf = sign_pdf_bytes(unsigned_pdf, key_path, cert_path)

    sha256_hash = sha256_hex(signed_pdf)

    storage = get_document_storage()
    pdf_path = storage.save(institution.id, document.id, signed_pdf)

    return IssuanceResult(short_code=short_code, sha256_hash=sha256_hash, pdf_path=pdf_path)
