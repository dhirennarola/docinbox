"""Read orders and dispatch notes from CSV and XLSX files."""

import csv
import io

from . import roles as roles_lib
from .text_rows import extract_header_fields


def rows_from_csv(content):
    """Return a list of rows (each a list of text cells) from CSV bytes or text."""
    if isinstance(content, bytes):
        for encoding in ("utf-8-sig", "cp1252"):
            try:
                content = content.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            content = content.decode("latin-1")
    sample = content[:2000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    return [[cell.strip() for cell in row] for row in csv.reader(io.StringIO(content), dialect)]


def rows_from_xlsx(content):
    """Return a list of rows from XLSX bytes (first sheet that has data)."""
    import openpyxl

    workbook = openpyxl.load_workbook(io.BytesIO(content), data_only=True, read_only=True)
    for sheet in workbook.worksheets:
        rows = [
            ["" if cell is None else (f"{cell:g}" if isinstance(cell, float) else str(cell)).strip() for cell in row]
            for row in sheet.iter_rows(values_only=True)
        ]
        rows = [row for row in rows if any(row)]
        if rows:
            return rows
    return []


def read_table(rows):
    """Turn rows into a document dict. Rows above the heading are read as header text."""
    head_index, roles = None, None
    for index, row in enumerate(rows):
        roles = roles_lib.header_roles(row)
        if roles:
            head_index = index
            break
    if head_index is None:
        return None
    preamble = "\n".join("  ".join(cell for cell in row if cell) for row in rows[:head_index])
    result = extract_header_fields(preamble)
    lines = []
    for row in rows[head_index + 1 :]:
        line = roles_lib.line_from_cells(row, roles)
        if line:
            lines.append(line)
    result["lines"] = lines
    return result
