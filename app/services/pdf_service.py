"""
PDF processing service for ResumeAI using PyMuPDF.

All PDF data is processed strictly in memory (never written to disk),
and extracted resume text is never logged.
"""

import pymupdf

PDF_MAGIC_BYTES = b"%PDF-"
MAX_PDF_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


class PDFProcessingError(Exception):
    """Raised when an uploaded PDF cannot be validated or extracted safely."""

    def __init__(self, message, status_code=400, error_code="PDF_ERROR", details=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}


def is_pdf_signature(pdf_bytes):
    """
    Verify that the raw bytes look like a PDF by checking for the `%PDF-`
    header signature near the start of the file (never trusting extension/MIME alone).
    """
    if not pdf_bytes:
        return False
    return pdf_bytes[:1024].lstrip().startswith(PDF_MAGIC_BYTES)


def extract_pdf_text(pdf_bytes, max_size_bytes=MAX_PDF_SIZE_BYTES):
    """
    Open a PDF from raw bytes in memory and extract text from all pages.

    Returns a dictionary containing:
        - text: cleaned extracted text across all pages
        - metadata: non-sensitive technical stats (page count, size, words, etc.)

    Raises:
        PDFProcessingError: for empty, oversized, invalid, encrypted, corrupted,
                            or scanned (no extractable text) PDFs.
    """
    if not pdf_bytes:
        raise PDFProcessingError(
            "The uploaded file is empty. Please choose a valid PDF resume.",
            status_code=400,
            error_code="EMPTY_FILE",
        )

    if len(pdf_bytes) > max_size_bytes:
        raise PDFProcessingError(
            "File is too large. Maximum allowed upload size is 5 MB.",
            status_code=413,
            error_code="FILE_TOO_LARGE",
        )

    if not is_pdf_signature(pdf_bytes):
        raise PDFProcessingError(
            "Invalid PDF content. The uploaded file does not appear to be a real PDF document.",
            status_code=400,
            error_code="INVALID_PDF_CONTENT",
        )

    doc = None
    try:
        # Open the PDF directly from memory without saving it to disk
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        raise PDFProcessingError(
            "Could not read this PDF file. It may be corrupted or malformed.",
            status_code=400,
            error_code="CORRUPTED_PDF",
        ) from None

    try:
        # Reject password-protected / encrypted PDFs
        if doc.is_encrypted or doc.needs_pass:
            raise PDFProcessingError(
                "This PDF is encrypted or password-protected. Please upload an unlocked PDF.",
                status_code=422,
                error_code="ENCRYPTED_PDF",
            )

        page_count = doc.page_count
        if page_count == 0:
            raise PDFProcessingError(
                "This PDF contains no pages.",
                status_code=422,
                error_code="EMPTY_PDF",
            )

        # Extract text page by page
        page_texts = []
        for page in doc:
            text = page.get_text("text") or ""
            cleaned = text.strip()
            if cleaned:
                page_texts.append(cleaned)

        full_text = "\n\n".join(page_texts).strip()

        # Detect scanned / image-only PDFs with no extractable text
        if not full_text:
            raise PDFProcessingError(
                "No extractable text was found in this PDF. It appears to be a scanned "
                "or image-only document. Please upload a text-based PDF resume.",
                status_code=422,
                error_code="SCANNED_PDF",
                details={"page_count": page_count},
            )

        # Collect only safe technical metadata (no personal fields like author/title)
        raw_metadata = doc.metadata or {}
        pdf_format = raw_metadata.get("format") or "PDF"

        return {
            "text": full_text,
            "metadata": {
                "page_count": page_count,
                "character_count": len(full_text),
                "word_count": len(full_text.split()),
                "size_bytes": len(pdf_bytes),
                "pdf_version": pdf_format,
            },
        }
    except PDFProcessingError:
        raise
    except Exception:
        raise PDFProcessingError(
            "An error occurred while reading the PDF content. The file may be corrupted.",
            status_code=400,
            error_code="PDF_READ_ERROR",
        ) from None
    finally:
        # Always release PyMuPDF resources promptly
        if doc is not None:
            doc.close()
