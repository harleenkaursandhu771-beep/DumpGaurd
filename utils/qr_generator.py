"""
QR Code Generator — Creates QR codes for contractor identification and disposal receipts.
QR data is encoded as JSON strings as per spec.
"""

import io
import json
import qrcode
from qrcode.constants import ERROR_CORRECT_H
from PIL import Image


def generate_contractor_qr(contractor_id: str, contractor_name: str) -> bytes:
    """
    Generate a QR code for a contractor.
    Encodes JSON: {"contractor_id": "...", "permit_id": "", "type": "disposal_receipt"}

    Returns:
        bytes: PNG image bytes of the QR code
    """
    data = json.dumps({
        "contractor_id": contractor_id,
        "permit_id": "",
        "type": "disposal_receipt"
    })

    qr = qrcode.QRCode(
        version=2,
        error_correction=ERROR_CORRECT_H,
        box_size=10,
        border=4
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#1a1a2e", back_color="white").convert("RGB")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    print(f"✅ QR code generated for contractor: {contractor_name}")
    return buffer.getvalue()


def generate_disposal_qr(receipt_id: str, permit_id: str, contractor_id: str) -> bytes:
    """
    Generate a QR code for a disposal receipt.
    Encodes JSON: {"contractor_id": "...", "permit_id": "...", "type": "disposal_receipt"}

    Returns:
        bytes: PNG image bytes of the QR code
    """
    data = json.dumps({
        "contractor_id": contractor_id,
        "permit_id": permit_id,
        "type": "disposal_receipt"
    })

    qr = qrcode.QRCode(
        version=2,
        error_correction=ERROR_CORRECT_H,
        box_size=10,
        border=4
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#0f3460", back_color="white").convert("RGB")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    print(f"✅ Disposal QR generated for receipt: {receipt_id}")
    return buffer.getvalue()
