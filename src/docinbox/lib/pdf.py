"""Read the text layer of a PDF, keeping table cells apart."""

import io

ROW_TOLERANCE = 3  # points: text this close in height is on the same row
CELL_GAP = "   "


def pdf_text(content):
    """Return the text of a PDF. Pieces of text on the same row are joined with three spaces,
    so table columns can be told apart. Returns "" if the PDF has no text layer."""
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(content))
        pages = []
        for page in reader.pages:
            pieces: list[tuple[float, float, str]] = []

            def visitor(text, cm, tm, font_dict, font_size, pieces=pieces):
                if text and text.strip():
                    # Position of the text on the page: the text matrix moved by the current matrix.
                    x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
                    y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
                    pieces.append((x, y, text.strip("\n")))

            page.extract_text(visitor_text=visitor)
            pages.append(_join_rows(pieces))
        return "\n".join(pages).strip()
    except Exception:  # broken or encrypted file: treat as no text
        return ""


def _join_rows(pieces):
    rows: list[list] = []
    for x, y, text in sorted(pieces, key=lambda p: (-p[1], p[0])):
        if rows and abs(rows[-1][0] - y) <= ROW_TOLERANCE:
            rows[-1][1].append((x, text))
        else:
            rows.append([y, [(x, text)]])
    return "\n".join(CELL_GAP.join(text.strip() for _x, text in sorted(cells)) for _y, cells in rows)
