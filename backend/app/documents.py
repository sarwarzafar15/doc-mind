import logging
import os
import re
from io import BytesIO
from zipfile import ZipFile

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator
from pypdf import PdfReader

logging.getLogger("pypdf").disabled = True
LIMIT = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024**2
PAGES = int(os.getenv("MAX_PDF_PAGES", "50"))


class Section(BaseModel):
    page: int | None = Field(None, ge=1, le=PAGES)
    text: str = Field(min_length=1, max_length=120000)

    @field_validator("text")
    @classmethod
    def readable(cls, text):
        if not text.strip() or "\x00" in text:
            raise ValueError("Unreadable text")
        return text


class Document(BaseModel):
    sections: list[Section] = Field(min_length=1, max_length=PAGES)

    @field_validator("sections")
    @classmethod
    def bounded(cls, sections):
        if sum(len(s.text) for s in sections) > 120000:
            raise ValueError("Document too long")
        return sections


def extract(name, data):
    if len(data) > LIMIT:
        raise HTTPException(413, "Upload exceeds the file size limit.")
    ext = name.lower().rpartition(".")[2] if "." in name else ""
    if ext not in {"txt", "pdf", "docx"}:
        raise HTTPException(415, "Choose PDF, DOCX or TXT.")
    try:
        if ext == "pdf":
            if not data.startswith(b"%PDF-"):
                raise ValueError
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted or len(reader.pages) > PAGES:
                raise HTTPException(422, f"Use an unlocked PDF of at most {PAGES} pages.")
            parts = ((i, page.extract_text()) for i, page in enumerate(reader.pages, 1))
        elif ext == "docx":
            with ZipFile(BytesIO(data)) as archive:
                if ("word/document.xml" not in archive.namelist()
                        or len(archive.filelist) > 1500
                        or sum(e.file_size for e in archive.filelist) > 20000000):
                    raise ValueError
            from docx import Document as Word
            from docx.table import Table
            def lines():
                for block in Word(BytesIO(data)).iter_inner_content():
                    if isinstance(block, Table):
                        for row in block.rows:
                            yield " | ".join(c.text for c in row.cells)
                    else:
                        yield block.text
            parts = [(None, "\n".join(lines()))]
        else:
            raw = data.decode("utf-8-sig")
            if raw.startswith(("%PDF-", "PK\x03\x04")) or re.search(r"[\x00-\x08\x0e-\x1f]", raw):
                raise ValueError
            parts = [(None, raw)]
        sections = []
        total = 0
        for page, raw in parts:
            clean = re.sub(r"\s+", " ", raw).strip()
            total += len(clean)
            if total > 120000:
                raise HTTPException(413, "Use a shorter document (120,000 characters maximum).")
            if clean:
                sections.append(Section(page=page, text=clean))
        return Document(sections=sections)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "No readable text. Check the file format or use OCR first.") from None
