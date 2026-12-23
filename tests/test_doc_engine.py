import io
import sys
from pathlib import Path

import docx
import openpyxl

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import doc_engine


def test_excel_2000_rows_multisheet_formulas_and_jitendra_lookup():
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Sales2025"
    ws1.append(["Name", "Date", "Amount"])
    expected_sum = 0
    for i in range(1, 1501):
        name = "Jitendra" if i in (5, 400, 1200) else f"User{i}"
        amt = i * 10
        expected_sum += amt
        ws1.append([name, "2025-06-15", amt])

    ws2 = wb.create_sheet("Summary")
    ws2.append(["Metric", "Value"])
    ws2.append(["TotalSales", "=SUM(Sales2025!C2:C1501)"])

    ws_hidden = wb.create_sheet("InternalNotes")
    ws_hidden.sheet_state = "hidden"
    ws_hidden.append(["Owner", "Note"])
    ws_hidden.append(["Jitendra", "Hidden sheet entry"])

    buf = io.BytesIO()
    wb.save(buf)
    parsed = doc_engine.extract_excel_deterministic(buf.getvalue(), "test_2000.xlsx")

    assert parsed["ok"] is True
    assert len(parsed["sheets"]) == 3
    assert parsed["sheets"][2]["hidden"] is True
    assert parsed["numeric_summary"]["Sales2025"]["Amount"]["sum"] == expected_sum

    q = doc_engine.query_excel_records(parsed, "Jitendra")
    assert q["match_count"] == 4
    coords = [m["coords"] for m in q["matches"]]
    assert "Sales2025!A6:C6" in coords
    assert "InternalNotes!A2:B2" in coords


def test_pdf_resume_extraction():
    pdf_path = BACKEND_DIR / "data" / "Jitendra_Kumar_Verma_Resume.pdf"
    parsed = doc_engine.extract_pdf_with_ocr(pdf_path.read_bytes(), pdf_path.name)
    assert parsed["ok"] is True
    assert parsed["pages"] >= 1
    full_text = "\n".join(c["text"] for c in parsed["chunks"])
    assert "JITENDRA KUMAR VERMA" in full_text
    assert "Marvedge" in full_text


def test_docx_complete_extraction():
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "Confidential Header"
    d.sections[0].footer.paragraphs[0].text = "Page Footer"
    d.add_paragraph("Vaani Document Intelligence")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text = "Item"
    t.cell(0, 1).text = "Cost"
    t.cell(1, 0).text = "Cloud"
    t.cell(1, 1).text = "100"
    buf = io.BytesIO()
    d.save(buf)

    parsed = doc_engine.extract_docx_complete(buf.getvalue(), "sample.docx")
    assert parsed["ok"] is True
    assert parsed["tables"] == 1
    joined = "\n".join(c["text"] for c in parsed["chunks"])
    assert "Confidential Header" in joined
    assert "Page Footer" in joined
    assert "Item | Cost" in joined
