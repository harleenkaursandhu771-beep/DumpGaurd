"""
Permit Certificate PDF Generator — Creates BBMP C&D Waste Permit certificates.
Uses the same reportlab style as the violation notice generator.
"""

import io
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import HexColor, white, grey
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def generate_permit_pdf(permit_data: dict, contractor_data: dict = None) -> bytes:
    """
    Generate a professional BBMP construction/demolition permit certificate PDF.

    Args:
        permit_data: dict with permit_id, project_name, address, etc.
        contractor_data: optional dict with name, company, phone, email

    Returns:
        bytes: PDF file content
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=inch, leftMargin=inch,
        topMargin=0.75 * inch, bottomMargin=inch
    )
    styles = getSampleStyleSheet()
    story = []

    contractor_data = contractor_data or {}

    # ─── BBMP LETTERHEAD ─────────────────────────────────────────────────────
    header_style = ParagraphStyle(
        "BBMPHeader", fontSize=16, fontName="Helvetica-Bold",
        alignment=TA_CENTER, textColor=HexColor("#1a3c6e"),
        spaceAfter=2 * mm
    )
    sub_header_style = ParagraphStyle(
        "BBMPSubHeader", fontSize=10, fontName="Helvetica",
        alignment=TA_CENTER, textColor=HexColor("#1a3c6e"),
        spaceAfter=1 * mm
    )
    address_style = ParagraphStyle(
        "BBMPAddress", fontSize=8, fontName="Helvetica",
        alignment=TA_CENTER, textColor=HexColor("#4a5568"),
        spaceAfter=4 * mm
    )

    story.append(Paragraph("BRUHAT BENGALURU MAHANAGARA PALIKE (BBMP)", header_style))
    story.append(Paragraph("C&amp;D Waste Management — Permit Division", sub_header_style))
    story.append(Paragraph(
        "N.R. Square, Bangalore - 560002 | Tel: 080-22975803 | www.bbmp.gov.in",
        address_style
    ))

    # Horizontal line
    line_data = [["" * 80]]
    line_table = Table(line_data, colWidths=[6.5 * inch])
    line_table.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 2, HexColor("#1a3c6e")),
    ]))
    story.append(line_table)
    story.append(Spacer(1, 0.15 * inch))

    # ─── GREEN PERMIT CERTIFICATE BANNER ─────────────────────────────────────
    banner_data = [["CONSTRUCTION / DEMOLITION PERMIT CERTIFICATE"]]
    banner_table = Table(banner_data, colWidths=[6.5 * inch], rowHeights=[0.55 * inch])
    banner_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#16a34a")),
        ("TEXTCOLOR", (0, 0), (-1, -1), white),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 15),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(banner_table)
    story.append(Spacer(1, 0.25 * inch))

    # ─── PERMIT METADATA ─────────────────────────────────────────────────────
    pid = permit_data.get("permit_id", "N/A")
    issued_raw = permit_data.get("issued_date", "")
    try:
        issued_dt = datetime.datetime.fromisoformat(issued_raw) if issued_raw else datetime.datetime.now()
    except Exception:
        issued_dt = datetime.datetime.now()

    expiry_raw = permit_data.get("expiry_date", "")
    try:
        expiry_dt = datetime.datetime.fromisoformat(expiry_raw) if expiry_raw else issued_dt + datetime.timedelta(days=365)
    except Exception:
        expiry_dt = issued_dt + datetime.timedelta(days=365)

    ref_no = f"BBMP/CDP/{issued_dt.strftime('%Y')}/{pid[:8].upper()}"

    meta_data = [
        ["Permit Reference:", ref_no],
        ["Permit ID:", pid],
        ["Date of Issue:", issued_dt.strftime("%d %B %Y")],
        ["Valid Until:", expiry_dt.strftime("%d %B %Y")],
        ["Status:", (permit_data.get("status") or ("Completed" if permit_data.get("disposal_confirmed") else "Active")).upper()],
    ]
    meta_table = Table(meta_data, colWidths=[2.2 * inch, 4 * inch])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#333333")),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [HexColor("#f8fafc"), white]),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#e2e8f0")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.2 * inch))

    # ─── CONTRACTOR DETAILS ──────────────────────────────────────────────────
    section_header = ParagraphStyle(
        "SectionHeader", fontSize=13, fontName="Helvetica-Bold",
        textColor=HexColor("#16a34a"), spaceBefore=4 * mm, spaceAfter=3 * mm
    )
    story.append(Paragraph("PERMIT HOLDER", section_header))

    contractor_info = [
        ["Name:", contractor_data.get("name", "N/A")],
        ["Company:", contractor_data.get("company", "N/A")],
        ["Phone:", contractor_data.get("phone", "N/A")],
        ["Email:", contractor_data.get("email", "N/A")],
        ["Contractor ID:", permit_data.get("contractor_id", "N/A")],
    ]
    c_table = Table(contractor_info, colWidths=[2.2 * inch, 4 * inch])
    c_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [HexColor("#f8fafc"), white]),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#e2e8f0")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(c_table)
    story.append(Spacer(1, 0.15 * inch))

    # ─── PROJECT DETAILS ─────────────────────────────────────────────────────
    story.append(Paragraph("PROJECT DETAILS", section_header))

    project_info = [
        ["Project Name:", permit_data.get("project_name", "N/A")],
        ["Address:", permit_data.get("address", "N/A")],
        ["Location (Lat, Lng):", f"{permit_data.get('lat', 'N/A')}, {permit_data.get('lng', 'N/A')}"],
        ["Floor Area:", f"{permit_data.get('floor_area_sqm', 'N/A')} sqm"],
        ["Floors:", str(permit_data.get("floors", "N/A"))],
        ["Project Type:", (permit_data.get("project_type", "N/A") or "N/A").title()],
        ["Material Type:", (permit_data.get("material_type", "N/A") or "N/A").title()],
        ["Est. Debris:", f"{permit_data.get('estimated_debris_tonnes', 'N/A')} Tonnes"],
    ]
    p_table = Table(project_info, colWidths=[2.2 * inch, 4 * inch])
    p_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [HexColor("#f8fafc"), white]),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#e2e8f0")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(p_table)
    story.append(Spacer(1, 0.25 * inch))

    # ─── TERMS ───────────────────────────────────────────────────────────────
    story.append(Paragraph("TERMS AND CONDITIONS", section_header))

    body_style = ParagraphStyle(
        "BodyText", fontSize=10, leading=16, spaceAfter=3 * mm
    )
    story.append(Paragraph(
        "This permit is granted under the provisions of the <b>Construction and Demolition Waste "
        "Management Rules, 2016</b> and the <b>BBMP Building Bye-Laws</b>.",
        body_style
    ))
    story.append(Paragraph("1. All C&amp;D waste must be disposed at authorized BBMP facilities.", body_style))
    story.append(Paragraph("2. Disposal receipts must be obtained and retained for verification.", body_style))
    story.append(Paragraph("3. This permit is non-transferable and valid only for the stated project.", body_style))
    story.append(Paragraph("4. Violation of these terms will result in penalties under KSPCB Act.", body_style))

    story.append(Spacer(1, 0.4 * inch))

    # ─── SIGNATURE BLOCK ─────────────────────────────────────────────────────
    story.append(Paragraph("____________________________", styles["Normal"]))
    story.append(Paragraph("<b>BBMP Permit Authority</b>", ParagraphStyle(
        "SigName", fontSize=11, fontName="Helvetica-Bold", spaceAfter=1 * mm
    )))
    story.append(Paragraph("C&amp;D Waste Management Division", ParagraphStyle(
        "SigDept", fontSize=9, textColor=HexColor("#4a5568")
    )))
    story.append(Paragraph("Bruhat Bengaluru Mahanagara Palike", ParagraphStyle(
        "SigOrg", fontSize=9, textColor=HexColor("#4a5568"), spaceAfter=4 * mm
    )))

    story.append(Spacer(1, 0.3 * inch))

    # ─── FOOTER ──────────────────────────────────────────────────────────────
    footer_line = Table([[""]], colWidths=[6.5 * inch])
    footer_line.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, -1), 1, HexColor("#cbd5e1")),
    ]))
    story.append(footer_line)
    story.append(Spacer(1, 2 * mm))

    footer_style = ParagraphStyle(
        "Footer", fontSize=7, textColor=grey, alignment=TA_CENTER, leading=10
    )
    story.append(Paragraph(
        "This is a computer-generated permit certificate issued by the DumpGuard Automated Compliance System. "
        "For queries, contact: bbmp-cdwaste@karnataka.gov.in | Helpline: 1533",
        footer_style
    ))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    print(f"Permit certificate PDF generated -- {len(pdf_bytes)} bytes")
    return pdf_bytes
