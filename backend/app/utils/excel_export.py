import csv
import io
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def generate_excel_report(
    *,
    title: str,
    headers: list[str],
    rows: list[list[Any]],
    summary_stats: dict[str, Any],
) -> bytes:
    """Generate a formatted OpenPyXL workbook with summary sheet, styled headers, auto-widths, and filters."""
    wb = Workbook()

    # Sheet 1: Data
    ws = wb.active
    ws.title = "Report Data"

    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)

    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in rows:
        ws.append(row)

    # Auto-fit column widths
    for col_idx, header in enumerate(headers, start=1):
        max_len = len(str(header))
        for row in rows:
            if col_idx - 1 < len(row) and row[col_idx - 1] is not None:
                max_len = max(max_len, len(str(row[col_idx - 1])))
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 48)

    if headers:
        last_col = get_column_letter(len(headers))
        last_row = max(len(rows) + 1, 1)
        ws.auto_filter.ref = f"A1:{last_col}{last_row}"
    ws.freeze_panes = "A2"

    # Sheet 2: Summary
    ws_summary = wb.create_sheet(title="Summary")
    ws_summary.append([title])
    ws_summary["A1"].font = Font(bold=True, size=14)
    ws_summary.append([])
    ws_summary.append(["Metric", "Value"])
    ws_summary["A3"].font = Font(bold=True)
    ws_summary["B3"].font = Font(bold=True)
    for k, v in summary_stats.items():
        ws_summary.append([k, v])
    ws_summary.column_dimensions["A"].width = 32
    ws_summary.column_dimensions["B"].width = 24

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_csv_report(*, headers: list[str], rows: list[list[Any]]) -> bytes:
    """Generate UTF-8 CSV bytes with BOM for Excel compatibility."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")
