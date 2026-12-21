"""Export the currently visible rows in the same column order as the original app."""
import csv
from scanner import COLUMNS


def _safe_csv_text(value):
    """Prevent spreadsheet applications interpreting scraped text as formulas."""
    value = str(value)
    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def export_rows(path: str, rows: list[dict], format_name: str) -> None:
    if format_name == "CSV":
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()
            # CSV has no string cell type; neutralize formula-like values.
            writer.writerows({key: _safe_csv_text(row.get(key, "")) for key in COLUMNS}
                            for row in rows)
    elif format_name == "Excel":
        from openpyxl import Workbook
        from openpyxl.cell import WriteOnlyCell
        book = Workbook(write_only=True)
        sheet = book.create_sheet("Image audit results")
        sheet.append(COLUMNS)
        for row in rows:
            cells = []
            for key in COLUMNS:
                cell = WriteOnlyCell(sheet, value=row.get(key, ""))
                cell.data_type = "s"
                cells.append(cell)
            sheet.append(cells)
        book.save(path)
    else:
        raise ValueError(f"Unsupported format: {format_name}")
