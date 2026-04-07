"""
PDF Notice Generator — Creates BBMP violation notices as PDF documents.
Features BBMP letterhead, red PENALTY NOTICE banner, signature block, KSPCB Act footer.
"""

import io
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import HexColor, white, grey
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def generate_violation_notice(violation_data: dict, contractor_data: dict, dump_data: dict = None) -> bytes:
    """
    Generate a professional BBMP violation notice PDF.

    Args:
        violation_data: dict with violation_id, violation_type, penalty_amount, status, issued_at
        contractor_data: dict with name, company, phone, email
        dump_data: optional dict with lat, lng, severity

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
    story.append(Paragraph("C&amp;D Waste Management Enforcement Division", sub_header_style))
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

    # ─── RED PENALTY NOTICE BANNER ────────────────────────────────────────────
    notice_style = ParagraphStyle(
        "PenaltyNotice", fontSize=20, fontName="Helvetica-Bold",
        alignment=TA_CENTER, textColor=white,
    )
    banner_data = [["⚠  PENALTY NOTICE"]]
    banner_table = Table(banner_data, colWidths=[6.5 * inch], rowHeights=[0.5 * inch])
    banner_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#dc2626")),
        ("TEXTCOLOR", (0, 0), (-1, -1), white),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 18),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(banner_table)
    story.append(Spacer(1, 0.25 * inch))

    # ─── NOTICE METADATA ─────────────────────────────────────────────────────
    now = datetime.datetime.now()
    vid = violation_data.get("violation_id", "N/A")
    ref_no = f"BBMP/CDE/{now.strftime('%Y')}/{vid[:8].upper()}"

    meta_data = [
        ["Notice Reference:", ref_no],
        ["Date of Issue:", now.strftime("%d %B %Y, %I:%M %p")],
        ["Violation ID:", vid],
    ]
    meta_table = Table(meta_data, colWidths=[2.2 * inch, 4 * inch])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#333333")),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.2 * inch))

    # ─── CONTRACTOR DETAILS ──────────────────────────────────────────────────
    section_header = ParagraphStyle(
        "SectionHeader", fontSize=13, fontName="Helvetica-Bold",
        textColor=HexColor("#dc2626"), spaceBefore=4 * mm, spaceAfter=3 * mm
    )
    story.append(Paragraph("CONTRACTOR DETAILS", section_header))

    contractor_info = [
        ["Name:", contractor_data.get("name", "N/A")],
        ["Company:", contractor_data.get("company", "N/A")],
        ["Phone:", contractor_data.get("phone", "N/A")],
        ["Email:", contractor_data.get("email", "N/A")],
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

    # ─── VIOLATION DETAILS ───────────────────────────────────────────────────
    story.append(Paragraph("VIOLATION DETAILS", section_header))

    penalty_amount = violation_data.get("penalty_amount", 0)
    violation_type = violation_data.get("violation_type", "illegal_dumping").replace("_", " ").title()

    violation_info = [
        ["Violation Type:", violation_type],
        ["Penalty Amount:", f"₹ {penalty_amount:,}"],
        ["Status:", violation_data.get("status", "issued").upper()],
    ]

    if dump_data:
        violation_info.append(["Dump Location:", f"{dump_data.get('lat', 'N/A')}, {dump_data.get('lng', 'N/A')}"])
        violation_info.append(["Severity:", dump_data.get("severity", "N/A").upper()])

    v_table = Table(violation_info, colWidths=[2.2 * inch, 4 * inch])
    v_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [HexColor("#f8fafc"), white]),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#e2e8f0")),
        ("PADDING", (0, 0), (-1, -1), 6),
        # Highlight penalty row in red
        ("TEXTCOLOR", (0, 1), (1, 1), HexColor("#dc2626")),
        ("FONTNAME", (0, 1), (1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (1, 1), 12),
    ]))
    story.append(v_table)
    story.append(Spacer(1, 0.25 * inch))

    # ─── LEGAL NOTICE BODY ───────────────────────────────────────────────────
    story.append(Paragraph("NOTICE TO COMPLY", section_header))

    body_style = ParagraphStyle(
        "BodyText", fontSize=10, leading=16, spaceAfter=3 * mm
    )
    story.append(Paragraph(
        f"This notice is issued under the provisions of the <b>Construction and Demolition Waste "
        f"Management Rules, 2016</b>, the <b>Solid Waste Management Rules, 2016</b>, and the "
        f"<b>Karnataka State Pollution Control Board (KSPCB) Act</b>.",
        body_style
    ))
    story.append(Paragraph(
        f"You are hereby directed to pay the penalty of <b>₹{penalty_amount:,}</b> "
        f"within <b>30 days</b> of receipt of this notice. Failure to comply will result in "
        f"further legal action including but not limited to:",
        body_style
    ))
    story.append(Paragraph("• Suspension / revocation of all active construction permits", body_style))
    story.append(Paragraph("• Additional penalties as prescribed under KSPCB Act", body_style))
    story.append(Paragraph("• Criminal prosecution under Environmental Protection Act, 1986", body_style))
    story.append(Paragraph("• Blacklisting from future BBMP contract eligibility", body_style))

    story.append(Spacer(1, 0.4 * inch))

    # ─── SIGNATURE BLOCK ─────────────────────────────────────────────────────
    story.append(Paragraph("____________________________", styles["Normal"]))
    story.append(Paragraph("<b>BBMP Enforcement Officer</b>", ParagraphStyle(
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
        "<b>Pay within 30 days or face legal action under KSPCB Act</b>",
        ParagraphStyle("FooterBold", fontSize=8, textColor=HexColor("#dc2626"),
                       alignment=TA_CENTER, spaceAfter=2 * mm)
    ))
    story.append(Paragraph(
        "This is a computer-generated notice issued by the DumpGuard Automated Compliance System. "
        "For disputes or queries, contact: bbmp-cdwaste@karnataka.gov.in | Helpline: 1533",
        footer_style
    ))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    print(f"📄 BBMP Violation notice PDF generated — {len(pdf_bytes)} bytes")
    return pdf_bytes
