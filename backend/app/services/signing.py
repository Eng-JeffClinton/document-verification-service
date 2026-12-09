"""
Document signing identity and PAdES signing.

`ensure_institution_signing_identity` generates a self-signed RSA key + X.509
certificate per institution and writes them to local disk the first time an
institution issues a document — this is the project's declared "demonstration
certificate" (see the proposal's Security section). In production, this whole
module is replaced with calls to AWS KMS: the private key is generated inside
KMS and never leaves it, the backend only ever sends a digest and receives a
signature back. Nothing outside this module needs to change for that swap.
"""

import io
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign import signers

from app.core.config import settings
from app.models.institution import Institution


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
