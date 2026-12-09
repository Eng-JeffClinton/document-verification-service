"""
Merges a DocumentTemplate's layout with a Document's data into an unsigned PDF.
Coordinates are treated as top-left pixel-style (x, y) on the chosen page size,
matching how a canvas-based frontend designer (Fabric.js, Phase 10) naturally
produces them. This module converts to ReportLab's bottom-left origin.
"""

import io

from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.models.document import Document
from app.models.template import DocumentTemplate
from app.services.qrcode_gen import generate_qr_png_bytes


def build_unsigned_pdf(
    template: DocumentTemplate,
    document: Document,
    institution_name: str,
    verification_url: str,
) -> bytes:
    page_size = LETTER if template.layout.get("page_size") == "LETTER" else A4
    width, height = page_size

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=page_size)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawCentredString(width / 2, height - 50, institution_name)
    pdf.setFont("Helvetica", 10)
    pdf.drawCentredString(width / 2, height - 68, "Issued via Document Verification Service")

    qr_image = ImageReader(io.BytesIO(generate_qr_png_bytes(verification_url)))

    elements = template.layout.get("elements", []) if isinstance(template.layout, dict) else []
    for element in elements:
        element_type = element.get("type")
        x = float(element.get("x", 50))
        y = height - float(element.get("y", 50))

        if element_type == "text":
            field = element.get("data_field")
            value = document.data.get(field, "") if field else element.get("static_text", "")
            pdf.setFont(element.get("font_family", "Helvetica"), element.get("font_size", 14))
            pdf.drawString(x, y, str(value))

        elif element_type == "qr_code":
            size = element.get("width", 100)
            pdf.drawImage(qr_image, x, y - size, width=size, height=size, mask="auto")

        elif element_type == "short_code":
            pdf.setFont("Helvetica-Bold", element.get("font_size", 12))
            pdf.drawString(x, y, document.short_code or "")

        elif element_type in ("image", "signature_image"):
            # Real uploaded logos/signature images arrive with the frontend
            # template designer (Phase 10). This is a placeholder box until then.
            box_width = element.get("width", 100)
            box_height = element.get("height", 50)
            pdf.setStrokeColorRGB(0.7, 0.7, 0.7)
            pdf.rect(x, y - box_height, box_width, box_height)
            pdf.setFont("Helvetica", 8)
            pdf.drawCentredString(
                x + box_width / 2, y - box_height / 2, element_type.replace("_", " ").title()
            )
        # Unknown element types are ignored rather than failing the whole document.

    pdf.setFont("Helvetica", 7)
    pdf.drawString(30, 20, f"Document ID: {document.id}")

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
