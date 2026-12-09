"""
Document signing identity and PAdES signing.

`ensure_institution_signing_identity` generates a self-signed RSA key + X.509
certificate per institution and writes them to local disk the first time an
institution issues a document. This is the project's declared "demonstration
certificate" (see the proposal's Security section). In production, this whole
module is replaced with calls to AWS KMS: the private key is generated inside
KMS and never leaves it, the backend only ever sends a digest and receives a
signature back. Nothing outside this module needs to change for that swap.
"""

import io
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign import signers
from pyhanko.sign.validation import validate_pdf_signature
from pyhanko_certvalidator import ValidationContext

from app.core.config import settings
from app.models.institution import Institution

# Our demo certs are self-signed with no CA, so chain-of-trust validation
# always fails loudly in pyhanko_certvalidator's logs. This is expected, not
# a bug (see Phase 5/6 notes in PROGRESS.md). Quiet it so verification calls don't
# spam the server log on every request.
logging.getLogger("pyhanko_certvalidator").setLevel(logging.CRITICAL)


def _generate_self_signed_identity(institution_name: str) -> tuple[bytes, bytes]:
    """Returns (private_key_pem, certificate_pem) for a demo signing identity."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, institution_name),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, institution_name),
            x509.NameAttribute(
                NameOID.ORGANIZATIONAL_UNIT_NAME, "Document Verification (Demo CA)"
            ),
        ]
    )
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=5 * 365))
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,  # non-repudiation
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(private_key, hashes.SHA256())
    )

    key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM)
    return key_pem, cert_pem


def ensure_institution_signing_identity(institution: Institution) -> tuple[str, str]:
    """Returns (key_path, cert_path), generating them on first use."""
    if institution.signing_key_path and institution.signing_cert_path:
        return institution.signing_key_path, institution.signing_cert_path

    key_pem, cert_pem = _generate_self_signed_identity(institution.name)

    institution_dir = Path(settings.keys_dir) / institution.id
    institution_dir.mkdir(parents=True, exist_ok=True)

    key_path = institution_dir / "signing_key.pem"
    cert_path = institution_dir / "signing_cert.pem"
    key_path.write_bytes(key_pem)
    cert_path.write_bytes(cert_pem)

    institution.signing_key_path = str(key_path)
    institution.signing_cert_path = str(cert_path)
    return str(key_path), str(cert_path)


def sign_pdf_bytes(pdf_bytes: bytes, key_path: str, cert_path: str) -> bytes:
    signer = signers.SimpleSigner.load(key_file=key_path, cert_file=cert_path, key_passphrase=None)

    writer = IncrementalPdfFileWriter(io.BytesIO(pdf_bytes))
    signature_meta = signers.PdfSignatureMetadata(field_name="DocumentVerificationSignature")
    output = signers.sign_pdf(writer, signature_meta, signer=signer)
    return output.getvalue()


def check_signature_intact(pdf_bytes: bytes) -> bool:
    """
    Cryptographic intactness check only (not full CA chain-of-trust, which a
    self-signed demo cert could never pass). Our verification endpoint relies
    on the institution's known cert in our own database for "who signed this",
    not generic PKI trust. See this module's docstring.
    """
    try:
        reader = PdfFileReader(io.BytesIO(pdf_bytes))
        if not reader.embedded_signatures:
            return False
        sig = reader.embedded_signatures[0]
        status = validate_pdf_signature(sig, ValidationContext(trust_roots=[], allow_fetching=False))
        return bool(status.intact and status.valid)
    except Exception:
        return False
