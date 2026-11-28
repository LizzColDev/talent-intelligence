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


def test_pdf_without_extractable_text_returns_no_text_detected(tmp_path):
    """A PDF containing no text should return no_text_detected."""

    pdf_path = tmp_path / "empty.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(pdf_path)
    document.close()

    result = extract_document(pdf_path)

    assert result.status == "no_text_detected"
    assert result.text == ""
    assert result.page_count == 1


def test_corrupted_pdf_raises_extraction_error(tmp_path):
    """A corrupted PDF should raise ExtractionError."""

    pdf_path = tmp_path / "corrupted.pdf"
    pdf_path.write_bytes(b"This is not a valid PDF document.")

    with pytest.raises(ExtractionError):
        extract_document(pdf_path)


def test_corrupted_docx_raises_extraction_error(tmp_path):
    """A corrupted DOCX should raise ExtractionError."""

    docx_path = tmp_path / "corrupted.docx"
    docx_path.write_bytes(b"This is not a valid DOCX document.")

    with pytest.raises(ExtractionError):
        extract_document(docx_path)


def test_password_protected_pdf_raises_extraction_error(tmp_path):
    """A password-protected PDF should raise ExtractionError."""

    pdf_path = tmp_path / "protected.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(
        pdf_path,
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner-password",
        user_pw="user-password",
    )
    document.close()

    with pytest.raises(ExtractionError, match="password-protected"):
        extract_document(pdf_path)
