"""
Vaani AI — Deterministic Document Intelligence & Excel Analytics Engine
Supports: XLSX/XLSM/XLS (every sheet, formulas + cached values, cell-level traceability),
PDF (multi-page + PyMuPDF/Tesseract OCR fallback), DOCX (paragraphs, tables, headers/footers), and CSV/TSV.
"""

import io
import re
import uuid
import logging
from typing import Any, Dict, List, Optional, Tuple

import openpyxl
import pandas as pd
from pypdf import PdfReader
import docx

logger = logging.getLogger("vaani.doc_engine")

# Session-scoped in-memory chunk store (isolated by doc_id)
DOCUMENT_INDEX: Dict[str, Dict[str, Any]] = {}


def extract_excel_deterministic(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Extract all worksheets, formulas, cached values, and cell-level rows from Excel."""
    wb_val = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=False)
    wb_frm = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=False, read_only=False)

    sheets_meta = []
    chunks: List[Dict[str, Any]] = []
    all_records: List[Dict[str, Any]] = []

    for sheet_name in wb_val.sheetnames:
        ws_v = wb_val[sheet_name]
        ws_f = wb_frm[sheet_name]
        is_hidden = ws_v.sheet_state != "visible"
        max_r = ws_v.max_row or 0
        max_c = ws_v.max_column or 0

        headers: List[str] = []
        if max_r >= 1:
            for c in range(1, max_c + 1):
                hv = ws_v.cell(1, c).value
                headers.append(str(hv).strip() if hv is not None else f"Col_{openpyxl.utils.get_column_letter(c)}")

        formula_cells = []
        sheet_rows_text = []
        for r in range(1, max_r + 1):
            row_vals = {}
            row_parts = []
            has_any = False
            for c in range(1, max_c + 1):
                col_letter = openpyxl.utils.get_column_letter(c)
                coord = f"{sheet_name}!{col_letter}{r}"
                val = ws_v.cell(r, c).value
                frm = ws_f.cell(r, c).value
                if isinstance(frm, str) and frm.startswith("="):
                    formula_cells.append({"cell": coord, "formula": frm, "cached_value": val})
                if val is not None or (isinstance(frm, str) and frm.startswith("=")):
                    has_any = True
                h_name = headers[c - 1] if c - 1 < len(headers) else col_letter
                row_vals[h_name] = val
                if val is not None:
                    row_parts.append(f"{col_letter}{r}={val}")
            if has_any:
                if r > 1:
                    all_records.append({"sheet": sheet_name, "row": r, "values": row_vals, "coords": f"{sheet_name}!A{r}:{openpyxl.utils.get_column_letter(max_c)}{r}"})
                if len(sheet_rows_text) < 250:
                    sheet_rows_text.append(f"Row {r}: " + " | ".join(row_parts))

        sheets_meta.append({
            "name": sheet_name,
            "hidden": is_hidden,
            "rows": max_r,
            "cols": max_c,
            "headers": headers,
            "formulas_count": len(formula_cells),
        })

        chunks.append({
            "source": f"Sheet '{sheet_name}'" + (" (hidden)" if is_hidden else ""),
            "text": f"=== Sheet: {sheet_name} ({max_r} rows x {max_c} cols) ===\nHeaders: {', '.join(headers)}\n"
                    + "\n".join(sheet_rows_text[:80])
                    + ("\nFormulas: " + "; ".join(f"{fc['cell']}={fc['formula']} (cached={fc['cached_value']})" for fc in formula_cells[:25]) if formula_cells else ""),
        })

    # Compute deterministic numeric summaries per sheet via pandas
    numeric_summary = {}
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    for sname in xls.sheet_names:
        try:
            df = xls.parse(sname)
            num_cols = df.select_dtypes(include="number")
            if not num_cols.empty:
                numeric_summary[sname] = {
                    col: {
                        "sum": float(num_cols[col].sum()),
                        "mean": round(float(num_cols[col].mean()), 4),
                        "min": float(num_cols[col].min()),
                        "max": float(num_cols[col].max()),
                        "count": int(num_cols[col].count()),
                    }
                    for col in num_cols.columns
                }
        except Exception:
            pass

    return {
        "ok": True,
        "type": "excel",
        "filename": filename,
        "sheets": sheets_meta,
        "total_records": len(all_records),
        "numeric_summary": numeric_summary,
        "records": all_records,
        "chunks": chunks,
    }


def query_excel_records(parsed_excel: Dict[str, Any], keyword: str) -> Dict[str, Any]:
    """Deterministically find every matching record across all worksheets with exact cell references."""
    kw = (keyword or "").strip().lower()
    matches = []
    for rec in parsed_excel.get("records", []):
        if any(kw in str(v).lower() for v in rec["values"].values() if v is not None):
            matches.append(rec)
    return {
        "keyword": keyword,
        "match_count": len(matches),
        "matches": matches,
    }


def extract_pdf_with_ocr(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Extract all PDF pages with PyPDF and PyMuPDF+Tesseract OCR fallback for scanned pages."""
    reader = PdfReader(io.BytesIO(file_bytes))
    chunks: List[Dict[str, Any]] = []
    ocr_pages = 0
    unreadable_pages = []

    fitz_doc = None
    for idx, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        source_tag = f"Page {idx}"
        if len(txt) < 30:
            try:
                import fitz
                import pytesseract
                from PIL import Image
                if fitz_doc is None:
                    fitz_doc = fitz.open(stream=file_bytes, filetype="pdf")
                pix = fitz_doc[idx - 1].get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_txt = (pytesseract.image_to_string(img) or "").strip()
                if ocr_txt:
                    txt = ocr_txt
                    source_tag = f"Page {idx} (OCR)"
                    ocr_pages += 1
                else:
                    unreadable_pages.append(idx)
            except Exception as e:
                unreadable_pages.append(idx)
                logger.warning("OCR fallback unavailable for %s page %d: %s", filename, idx, e)
        if txt:
            chunks.append({"source": source_tag, "text": f"[{source_tag}]\n{txt}"})

    return {
        "ok": True,
        "type": "pdf",
        "filename": filename,
        "pages": len(reader.pages),
        "ocr_pages": ocr_pages,
        "unreadable_pages": unreadable_pages,
        "chunks": chunks,
    }


def extract_docx_complete(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Extract paragraphs, tables, headers, footers, and properties from DOCX."""
    doc_obj = docx.Document(io.BytesIO(file_bytes))
    parts: List[str] = []
    for p in doc_obj.paragraphs:
        if p.text.strip():
            parts.append(p.text.strip())
    for t_idx, table in enumerate(doc_obj.tables, start=1):
        rows_txt = []
        for row in table.rows:
            rows_txt.append(" | ".join(cell.text.strip().replace("\n", " ") for cell in row.cells))
        if rows_txt:
            parts.append(f"[Table {t_idx}]\n" + "\n".join(rows_txt))
    for sec in doc_obj.sections:
        hdr = " ".join(p.text.strip() for p in sec.header.paragraphs if p.text.strip())
        ftr = " ".join(p.text.strip() for p in sec.footer.paragraphs if p.text.strip())
        if hdr:
            parts.append(f"[Header] {hdr}")
        if ftr:
            parts.append(f"[Footer] {ftr}")

    full_text = "\n\n".join(parts)
    chunk_size = 3500
    chunks = [
        {"source": f"Section {i // chunk_size + 1}", "text": full_text[i:i + chunk_size]}
        for i in range(0, max(1, len(full_text)), chunk_size)
    ]
    return {
        "ok": True,
        "type": "docx",
        "filename": filename,
        "paragraphs": len(doc_obj.paragraphs),
        "tables": len(doc_obj.tables),
        "chunks": chunks,
    }


def index_document(parsed: Dict[str, Any], session_id: str = "default") -> str:
    doc_id = str(uuid.uuid4())[:12]
    DOCUMENT_INDEX[doc_id] = {"session_id": session_id, **parsed}
    return doc_id


def retrieve_chunks(doc_id: str, query: str, top_k: int = 6) -> List[Dict[str, Any]]:
    doc = DOCUMENT_INDEX.get(doc_id)
    if not doc:
        return []
    terms = [t for t in re.findall(r"\w+", (query or "").lower()) if len(t) > 2]
    scored = []
    for ch in doc.get("chunks", []):
        low = ch["text"].lower()
        score = sum(low.count(t) for t in terms)
        scored.append((score, ch))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:top_k]]
