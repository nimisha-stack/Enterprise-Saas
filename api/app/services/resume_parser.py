"""
app/services/resume_parser.py — extract plain text from real resume files.

Supports PDF (pypdf), DOCX (python-docx), and plain text. Used when resumes
arrive as files rather than pre-parsed text from the ATS. Returns "" on failure
so one bad file never breaks a screening run.
"""
from __future__ import annotations
import logging

log = logging.getLogger("recruit.resume")


def extract_text(file_bytes: bytes, filename: str) -> str:
    name = (filename or "").lower()
    try:
        if name.endswith(".pdf"):
            return _from_pdf(file_bytes)
        if name.endswith(".docx"):
            return _from_docx(file_bytes)
        if name.endswith((".txt", ".md")):
            return file_bytes.decode("utf-8", errors="ignore")
    except Exception as exc:  # noqa: BLE001
        log.warning("resume parse failed for %s: %s", filename, exc)
    # last resort: best-effort decode
    return file_bytes.decode("utf-8", errors="ignore")


def _from_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    import io
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


def _from_docx(data: bytes) -> str:
    import docx  # python-docx
    import io
    doc = docx.Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs).strip()
