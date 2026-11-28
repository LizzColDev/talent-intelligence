import hashlib

import pymupdf
import pytest
from docx import Document

from talent_intelligence.ingestion.extractor import (
    ExtractionError,
    UnsupportedFormatError,
    extract_document,
)


def create_test_pdf(path):
    """Create a PDF containing sample text."""

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Talent Intelligence test document")
    document.save(str(path))
    document.close()


def create_test_docx(path):
    """Create a DOCX with paragraphs and a table."""

    document = Document()
    document.add_paragraph("Professional experience")

    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Company"
    table.cell(0, 1).text = "Position"

    document.save(str(path))


def test_extract_pdf(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    create_test_pdf(pdf_path)

    result = extract_document(pdf_path)

    assert result.format == "pdf"
    assert result.status == "success"
    assert result.page_count == 1
    assert "Talent Intelligence test document" in result.text


def test_extract_docx_with_table(tmp_path):
    docx_path = tmp_path / "sample.docx"
    create_test_docx(docx_path)

    result = extract_document(docx_path)

    assert result.format == "docx"
    assert result.status == "success"
    assert "Professional experience" in result.text
    assert "Company | Position" in result.text


def test_empty_docx_returns_no_text(tmp_path):
    docx_path = tmp_path / "empty.docx"
    Document().save(str(docx_path))

    result = extract_document(docx_path)

    assert result.status == "no_text_detected"
    assert result.text == ""


def test_unsupported_format_raises_error(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Test content")

    with pytest.raises(UnsupportedFormatError):
        extract_document(file_path)


def test_missing_file_raises_error(tmp_path):
    file_path = tmp_path / "missing.pdf"

    with pytest.raises(ExtractionError):
        extract_document(file_path)


def test_sha256_matches_original_file(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    create_test_pdf(pdf_path)

    expected_hash = hashlib.sha256(pdf_path.read_bytes()).hexdigest()

    result = extract_document(pdf_path)

    assert result.sha256 == expected_hash
    assert result.size_bytes == pdf_path.stat().st_size
