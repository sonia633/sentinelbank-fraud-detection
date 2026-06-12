"""Report generation: PDF and Excel exports of fraud statistics."""
from __future__ import annotations

import io
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.services import analytics_service


def generate_excel_report(db: Session) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    stats = analytics_service.get_stats(db)
    charts = analytics_service.get_charts(db)

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"

    header_fill = PatternFill("solid", fgColor="1F2937")
    header_font = Font(color="FFFFFF", bold=True)

    ws["A1"] = "SentinelBank — Fraud Detection Report"
    ws["A1"].font = Font(size=14, bold=True)
    ws["A2"] = f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}"

    rows = [
        ("Metric", "Value"),
        ("Total Customers", stats.total_customers),
        ("Total Accounts", stats.total_accounts),
        ("Total Transactions", stats.total_transactions),
        ("Fraudulent Transactions", stats.fraudulent_transactions),
        ("Fraud Rate (%)", stats.fraud_rate),
        ("Financial Exposure", stats.total_financial_exposure),
        ("Open Alerts", stats.open_alerts),
        ("Open Investigations", stats.open_investigations),
    ]
    for i, (k, v) in enumerate(rows, start=4):
        ws[f"A{i}"] = k
        ws[f"B{i}"] = v
        if i == 4:
            for cell in (ws[f"A{i}"], ws[f"B{i}"]):
                cell.fill = header_fill
                cell.font = header_font

    risk_ws = wb.create_sheet("Risk Distribution")
    risk_ws.append(["Risk Level", "Count"])
    rd = charts.risk_distribution
    for level, count in [("Low", rd.low), ("Medium", rd.medium), ("High", rd.high), ("Critical", rd.critical)]:
        risk_ws.append([level, count])

    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 20

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def generate_pdf_report(db: Session) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    stats = analytics_service.get_stats(db)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="Fraud Detection Report")
    styles = getSampleStyleSheet()
    story = [
        Paragraph("SentinelBank — Fraud Detection Report", styles["Title"]),
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
            styles["Normal"],
        ),
        Spacer(1, 18),
    ]

    data = [
        ["Metric", "Value"],
        ["Total Customers", str(stats.total_customers)],
        ["Total Accounts", str(stats.total_accounts)],
        ["Total Transactions", str(stats.total_transactions)],
        ["Fraudulent Transactions", str(stats.fraudulent_transactions)],
        ["Fraud Rate (%)", str(stats.fraud_rate)],
        ["Financial Exposure", f"${stats.total_financial_exposure:,.2f}"],
        ["Open Alerts", str(stats.open_alerts)],
        ["Open Investigations", str(stats.open_investigations)],
    ]
    table = Table(data, colWidths=[260, 200])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F4F6")]),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(table)
    doc.build(story)
    return buffer.getvalue()
