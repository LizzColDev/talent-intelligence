"""Document extraction module for Talent Intelligence.

Extracts text and metadata from PDF and DOCX files.
Original documents are never modified.
"""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import pymupdf
from docx import Document
from docx.document import Document as DocumentObject
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P


class UnsupportedFormatError(Exception):
    """Raised when a document format is not supported."""


class ExtractionError(Exception):
    """Raised when a document cannot be processed."""


@dataclass
class ExtractionResult:
    """Structured result returned by the document extractor."""

    filename: str
    format: str
    size_bytes: int
    sha256: str
    text: str
    page_count: int | None
    status: str


def calculate_sha256(file_path: Path) -> str:
    """Calculate the SHA-256 fingerprint without modifying the file."""

    digest = sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def extract_pdf(file_path: Path) -> tuple[str, int]:
    """Extract text from a PDF and return its text and page count."""

    try:
        with pymupdf.open(str(file_path)) as document:
            if document.needs_pass:
                raise ExtractionError("The PDF is password-protected.")

            pages = [page.get_text("text") for page in document]

            return "\n\n".join(pages).strip(), len(document)

    except ExtractionError:
        raise
    except Exception as error:
        raise ExtractionError(f"Could not read PDF: {error}") from error


def iter_docx_blocks(document: DocumentObject):
    """Iterate through DOCX paragraphs and tables in document order."""

    body = document.element.body

    for block in body.iterchildren():
        if isinstance(block, CT_P):
            yield Paragraph(block, document)

        elif isinstance(block, CT_Tbl):
            yield Table(block, document)


def extract_docx(file_path: Path) -> str:
    """Extract paragraphs and tables from a DOCX document."""

    try:
        document = Document(str(file_path))
        content = []

        for block in iter_docx_blocks(document):

            if isinstance(block, Paragraph):
                text = block.text.strip()

                if text:
                    content.append(text)

            elif isinstance(block, Table):
                for row in block.rows:
                    cells = [
                        cell.text.strip().replace("\n", " | ") for cell in row.cells
                    ]

                    content.append(" | ".join(cells))

        return "\n".join(content).strip()

    except Exception as error:
        raise ExtractionError(f"Could not read DOCX: {error}") from error


def extract_document(file_path: str | Path) -> ExtractionResult:
    """Extract text and metadata from a PDF or DOCX document."""

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise ExtractionError("The specified file does not exist.")

    extension = path.suffix.lower()

    if extension not in {".pdf", ".docx"}:
        raise UnsupportedFormatError(
            f"Unsupported file format: {extension or 'unknown'}"
        )

    try:
        size_bytes = path.stat().st_size
        fingerprint = calculate_sha256(path)

        if extension == ".pdf":
            text, page_count = extract_pdf(path)
            document_format = "pdf"

        else:
            text = extract_docx(path)
            page_count = None
            document_format = "docx"

        status = "success" if text else "no_text_detected"

        return ExtractionResult(
            filename=path.name,
            format=document_format,
            size_bytes=size_bytes,
            sha256=fingerprint,
            text=text,
            page_count=page_count,
            status=status,
        )

    except (ExtractionError, UnsupportedFormatError):
        raise
    except Exception as error:
        raise ExtractionError(f"Document processing failed: {error}") from error
