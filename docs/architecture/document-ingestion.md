
# Document Ingestion Module

## Purpose

The document ingestion module extracts text and metadata from PDF and DOCX
files without modifying the original documents.

## Supported formats

- PDF: text extraction using PyMuPDF.
- DOCX: paragraph and table extraction using python-docx.

## Processing flow

1. Receive a document path.
2. Validate file existence and format.
3. Calculate file size and SHA-256 fingerprint.
4. Extract document content.
5. Assign an extraction status.
6. Return a structured ExtractionResult.

## Extraction statuses

- success: text was extracted.
- no_text_detected: no extractable text was found.

The second status does not establish that a document is scanned.
OCR detection and processing are future capabilities.

## Error handling

- UnsupportedFormatError: unsupported document extension.
- ExtractionError: missing, unreadable or invalid document.

## Design principles

- Original documents are read-only.
- Extraction is separated from professional interpretation.
- Errors are explicit and controlled.
- Results contain document traceability metadata.

## Current limitations

- No OCR support.
- Complex visual layouts are not reconstructed.
- DOCX headers, footers and text inside images are not extracted.
- Nested tables and some advanced Word structures require additional testing.
- No semantic analysis or candidate profiling is performed.
