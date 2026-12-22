from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)

OUTPUT = Path("data/06_delivery_delay_compensation_policy.pdf")

pdfmetrics.registerFont(
    TTFont("ArialUnicode", r"C:\Windows\Fonts\segoeui.ttf")
)

styles = getSampleStyleSheet()

styles.add(ParagraphStyle(
    name="PolicyTitle",
    parent=styles["Title"],
    fontName="ArialUnicode",
    fontSize=18,
    leading=23,
    alignment=TA_CENTER,
    spaceAfter=8,
))

styles.add(ParagraphStyle(
    name="PolicyMeta",
    parent=styles["Normal"],
    fontName="ArialUnicode",
    fontSize=8,
    leading=12,
    alignment=TA_CENTER,
    textColor=colors.grey,
))

styles.add(ParagraphStyle(
    name="PolicyHeading",
    parent=styles["Heading2"],
    fontName="ArialUnicode",
    fontSize=12,
    leading=16,
    spaceBefore=10,
    spaceAfter=5,
))

styles.add(ParagraphStyle(
    name="PolicyBody",
    parent=styles["BodyText"],
    fontName="ArialUnicode",
    fontSize=9.5,
    leading=14,
    spaceAfter=7,
))

story = []

story.append(Paragraph(
    "Delivery Delay Compensation Policy",
    styles["PolicyTitle"]
))

story.append(Paragraph(
    "Helix Store | Demo Knowledge Base Document | "
    "Version 1.0 | 11 December 2026",
    styles["PolicyMeta"]
))

story.append(Spacer(1, 5 * mm))

story.append(Paragraph(
    "<b>Document status:</b> Synthetic sample policy for development, "
    "RAG retrieval, and agent evaluation. These terms are fictional "
    "and must not be presented as the terms of a real business.",
    styles["PolicyBody"]
))

sections = [
    (
        "1. Purpose",
        "This is a fictional, explicit compensation policy for testing "
        "the Helix Support AI delivery-delay workflow. It is not a real "
        "merchant offer or legal commitment."
    ),
    (
        "2. Eligibility",
        "A prepaid order may qualify when it is delivered more than "
        "3 calendar days after the latest estimated delivery date "
        "recorded for that shipment, and the delay is attributable to "
        "the delivery process. The order must not have been cancelled "
        "or refunded in full."
    ),
    (
        "3. Compensation amount",
        "Eligible customers may receive a one-time coupon worth ₹100 "
        "for each qualifying delayed order. The coupon value is capped "
        "at ₹500 per customer in a calendar month. The demo workflow "
        "should apply the ₹100 standard value unless an authorized "
        "policy administrator changes the policy."
    ),
    (
        "4. Exclusions",
        "Compensation is not available for Cash on Delivery orders, "
        "customer-requested delivery holds, incorrect or incomplete "
        "addresses supplied by the customer, refused delivery, force "
        "majeure events, or delays caused by the customer being "
        "unavailable after a delivery attempt."
    ),
    (
        "5. Assessment",
        "Check the order payment status, latest estimated delivery date, "
        "actual delivery date, carrier events, cancellation/refund status, "
        "and prior compensation records. Do not calculate eligibility "
        "from an outdated ETA if a newer ETA exists."
    ),
    (
        "6. Before delivery",
        "If the order is still in transit and the latest ETA has passed "
        "by more than 3 days, create a carrier escalation. Compensation "
        "should be assessed after delivery or after an authorized "
        "lost-shipment resolution, not merely because tracking is "
        "temporarily delayed."
    ),
    (
        "7. Approval and communication",
        "Only an authorized support workflow may issue compensation. "
        "The agent must not promise a coupon before eligibility and "
        "issuance are confirmed. Record the order number, reason, "
        "amount, and coupon reference."
    ),
    (
        "8. Example",
        "If the latest ETA is 10 December and the order is delivered "
        "on 14 December, the delivery is 4 calendar days late and may "
        "qualify if all other conditions are met. If delivered on "
        "13 December, it is 3 days late and does not meet the "
        "'more than 3 days' threshold."
    ),
    (
        "9. Agent response",
        "Explain the recorded ETA and delivery date, the eligibility "
        "result, and any exclusion that applies. If dates or carrier "
        "events are missing, state that eligibility cannot yet be "
        "confirmed and escalate for verification."
    ),
]

for heading, body in sections:
    story.append(Paragraph(heading, styles["PolicyHeading"]))
    story.append(Paragraph(body, styles["PolicyBody"]))

doc = SimpleDocTemplate(
    str(OUTPUT),
    pagesize=A4,
    rightMargin=20 * mm,
    leftMargin=20 * mm,
    topMargin=18 * mm,
    bottomMargin=18 * mm,
    title="Delivery Delay Compensation Policy",
    author="Helix Store - Demo Knowledge Base",
)

doc.build(story)

print(f"PDF regenerated successfully: {OUTPUT}")

