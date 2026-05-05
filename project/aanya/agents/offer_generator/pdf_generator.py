"""Renders an :class:`OfferLetter` to a polished PDF using reportlab.

Layout sections (top to bottom):

  1. Header band: company name placeholder + offer issuance date.
  2. Title block: "Offer of Employment" plus candidate name and role.
  3. Personalised opening prose (Gemini-drafted, 3-5 sentences).
  4. Compensation table: Base salary, Joining bonus, Total CTC, Equity.
  5. Joining details table: joining date, notice period, location.
  6. Perks bulleted list.
  7. Closing prose with the "Looking forward to having you" line.
  8. Signature block: "By signing below, you accept the offer terms."
  9. Footer: "Confidential - for {candidate_name} only" + expiry warning.

The output is plain ``bytes`` so the caller can stream it to Cloud
Storage, attach it to an email, or hand it directly to DocuSign.
"""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .schemas import OfferContext, OfferLetter

# Indigo brand accent used on titles and table headers; matches the
# HireJays UI's primary action colour (#4F46E5).
_INDIGO = colors.HexColor("#4F46E5")
_INDIGO_LIGHT = colors.HexColor("#EEF2FF")
_TEXT_DARK = colors.HexColor("#111827")
_TEXT_MUTED = colors.HexColor("#6B7280")
_BORDER = colors.HexColor("#E5E7EB")

_BASE_FONT = "Helvetica"
_BASE_FONT_BOLD = "Helvetica-Bold"


def _stylesheet() -> dict[str, ParagraphStyle]:
    """Build the per-document paragraph stylesheet.

    Returns:
        A mapping of style name to :class:`ParagraphStyle`.
    """
    base = getSampleStyleSheet()["Normal"]
    return {
        "header": ParagraphStyle(
            "header",
            parent=base,
            fontName=_BASE_FONT_BOLD,
            fontSize=10,
            textColor=_INDIGO,
            alignment=TA_LEFT,
        ),
        "header_right": ParagraphStyle(
            "header_right",
            parent=base,
            fontName=_BASE_FONT,
            fontSize=10,
            textColor=_TEXT_MUTED,
            alignment=TA_LEFT,
        ),
        "title": ParagraphStyle(
            "title",
            parent=base,
            fontName=_BASE_FONT_BOLD,
            fontSize=22,
            textColor=_INDIGO,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            parent=base,
            fontName=_BASE_FONT,
            fontSize=12,
            textColor=_TEXT_DARK,
            alignment=TA_CENTER,
            spaceAfter=18,
        ),
        "section_heading": ParagraphStyle(
            "section_heading",
            parent=base,
            fontName=_BASE_FONT_BOLD,
            fontSize=12,
            textColor=_INDIGO,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base,
            fontName=_BASE_FONT,
            fontSize=10.5,
            textColor=_TEXT_DARK,
            leading=15,
            spaceAfter=8,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base,
            fontName=_BASE_FONT,
            fontSize=10.5,
            textColor=_TEXT_DARK,
            leading=15,
            leftIndent=14,
            bulletIndent=2,
        ),
        "footer": ParagraphStyle(
            "footer",
            parent=base,
            fontName=_BASE_FONT,
            fontSize=8.5,
            textColor=_TEXT_MUTED,
            alignment=TA_CENTER,
        ),
        "signature_label": ParagraphStyle(
            "signature_label",
            parent=base,
            fontName=_BASE_FONT_BOLD,
            fontSize=10,
            textColor=_TEXT_DARK,
            spaceBefore=4,
        ),
        "signature_value": ParagraphStyle(
            "signature_value",
            parent=base,
            fontName=_BASE_FONT,
            fontSize=10,
            textColor=_TEXT_MUTED,
        ),
    }


def _format_inr_lakhs(amount_lpa: float) -> str:
    """Format an INR-Lakhs amount as ``Rs. X.XX LPA``.

    Args:
        amount_lpa: Amount in INR Lakhs Per Annum.

    Returns:
        A human-readable rupee string suitable for display.
    """
    return f"Rs. {amount_lpa:,.2f} LPA"


def _prose_to_paragraphs(prose: str, body_style: ParagraphStyle) -> list[Paragraph]:
    """Split a markdown-flavoured prose blob into reportlab paragraphs.

    Empty lines act as paragraph separators. Single newlines inside a
    paragraph are treated as soft breaks via ``<br/>``.

    Args:
        prose: The raw prose string from the LLM drafter.
        body_style: The :class:`ParagraphStyle` to apply to each paragraph.

    Returns:
        A list of :class:`Paragraph` flowables.
    """
    blocks = [block.strip() for block in prose.split("\n\n") if block.strip()]
    paragraphs: list[Paragraph] = []
    for block in blocks:
        # Soft line breaks inside a block become <br/> so reportlab
        # respects the LLM's intent.
        html = block.replace("\n", "<br/>")
        paragraphs.append(Paragraph(html, body_style))
    return paragraphs


def _build_compensation_table(letter: OfferLetter) -> Table:
    """Build the indigo-accented compensation table.

    Args:
        letter: The offer letter providing salary, bonus, and equity.

    Returns:
        A configured :class:`Table` ready to add to the doc story.
    """
    total_ctc = letter.base_salary_lpa + letter.joining_bonus_lpa
    rows = [
        ["Component", "Annual (INR LPA)"],
        ["Base salary", _format_inr_lakhs(letter.base_salary_lpa)],
        [
            "Joining bonus (one-time)",
            _format_inr_lakhs(letter.joining_bonus_lpa),
        ],
        ["Total CTC (Year 1)", _format_inr_lakhs(total_ctc)],
        [
            "Equity grant (units, vesting per policy)",
            f"{letter.equity_units:,}",
        ],
    ]
    table = Table(rows, colWidths=[100 * mm, 70 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _INDIGO),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), _BASE_FONT_BOLD),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _INDIGO_LIGHT]),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, _BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    return table


def _build_joining_details_table(context: OfferContext) -> Table:
    """Build the small details table (joining date, notice, location).

    Args:
        context: The offer context with joining and location data.

    Returns:
        A :class:`Table` flowable.
    """
    rows = [
        ["Joining date", context.joining_date.strftime("%d %B %Y")],
        ["Notice period", f"{context.notice_period_days} days"],
        ["Work location", context.location],
        [
            "Employment type",
            context.employment_type.replace("_", " ").title(),
        ],
    ]
    table = Table(rows, colWidths=[60 * mm, 110 * mm])
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), _BASE_FONT_BOLD),
                ("FONTNAME", (1, 0), (1, -1), _BASE_FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("TEXTCOLOR", (0, 0), (-1, -1), _TEXT_DARK),
                ("LINEBELOW", (0, 0), (-1, -1), 0.25, _BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _build_signature_block(context: OfferContext) -> Table:
    """Build the side-by-side candidate / company signature block.

    Args:
        context: The offer context (for the candidate name label).

    Returns:
        A two-column :class:`Table` flowable.
    """
    line = "_" * 32
    rows = [
        [line, line],
        [
            f"{context.candidate_name}",
            f"For {context.company_name}",
        ],
        ["Date: ____________", "Date: ____________"],
    ]
    table = Table(rows, colWidths=[85 * mm, 85 * mm])
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), _BASE_FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("TEXTCOLOR", (0, 0), (-1, -1), _TEXT_DARK),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def generate_offer_pdf(letter: OfferLetter, context: OfferContext) -> bytes:
    """Render an offer letter to a polished A4 PDF.

    The PDF interleaves the LLM-drafted prose with deterministic data
    tables (compensation, joining details) so the warm copy never drifts
    from the agreed numbers.

    Args:
        letter: The offer letter holding the personalised prose, agreed
            compensation, and the offer identifier.
        context: The original offer context, providing the candidate
            name, role, location, perks, and other display fields not
            stored on the letter itself.

    Returns:
        The full PDF as a ``bytes`` object, ready to upload to GCS or
        forward to DocuSign.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=22 * mm,
        rightMargin=22 * mm,
        topMargin=22 * mm,
        bottomMargin=22 * mm,
        title=f"Offer Letter - {context.candidate_name}",
        author=context.company_name,
        subject=f"Offer of Employment - {context.job_title}",
    )

    styles = _stylesheet()
    story: list = []

    # 1. Header band: company name + issuance date.
    issued_on = datetime.now(timezone.utc).strftime("%d %B %Y")
    header = Table(
        [
            [
                Paragraph(
                    f"<b>HireJays / {context.company_name}</b>",
                    styles["header"],
                ),
                Paragraph(f"Issued: {issued_on}", styles["header_right"]),
            ]
        ],
        colWidths=[100 * mm, 70 * mm],
    )
    header.setStyle(
        TableStyle(
            [
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.75, _INDIGO),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(header)
    story.append(Spacer(1, 14))

    # 2. Title + candidate / role line.
    story.append(Paragraph("Offer of Employment", styles["title"]))
    story.append(
        Paragraph(
            f"<b>{context.candidate_name}</b> &nbsp;|&nbsp; {context.job_title}",
            styles["subtitle"],
        )
    )

    # 3. Personalised opening prose.
    for paragraph in _prose_to_paragraphs(letter.personalized_prose, styles["body"]):
        story.append(paragraph)

    # 4. Compensation table.
    story.append(Paragraph("Compensation", styles["section_heading"]))
    story.append(_build_compensation_table(letter))
    story.append(Spacer(1, 10))

    # 5. Joining details table.
    story.append(Paragraph("Joining details", styles["section_heading"]))
    story.append(_build_joining_details_table(context))
    story.append(Spacer(1, 10))

    # 6. Perks bulleted list (if any).
    if context.perks:
        story.append(Paragraph("Perks and benefits", styles["section_heading"]))
        for perk in context.perks:
            story.append(Paragraph(perk, styles["bullet"], bulletText="•"))
        story.append(Spacer(1, 6))

    # 7. Closing prose (rendered separately so the LLM can split it).
    closing_marker = "Looking forward to having you on the team."
    if closing_marker not in letter.personalized_prose:
        # Fallback: ensure the closing line is always present.
        story.append(Paragraph(closing_marker, styles["body"]))

    # 8. Signature block.
    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "By signing below, you accept the offer terms.",
            styles["signature_label"],
        )
    )
    story.append(Spacer(1, 18))
    story.append(_build_signature_block(context))
    story.append(Spacer(1, 14))

    # 9. Footer line.
    expiry_str = context.expiry_date.strftime("%d %B %Y")
    footer_text = (
        f"Confidential - for {context.candidate_name} only. "
        f"Please accept and e-sign by <b>{expiry_str}</b>; this offer "
        f"will lapse automatically if not signed by then."
    )
    story.append(Paragraph(footer_text, styles["footer"]))

    doc.build(story)
    return buffer.getvalue()
