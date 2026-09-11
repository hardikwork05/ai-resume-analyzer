from io import BytesIO
from pathlib import Path

from docx import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


def validate_resume_filename(filename: str) -> None:
    """Reject unsupported files before parsing."""
    if Path(filename).suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Only PDF and DOCX resumes are supported")


async def extract_text_from_upload(filename: str, file_bytes: bytes) -> str:
    """Extract text from a resume upload.

    PDF and DOCX parsing are separate because they use different libraries and data structures.
    """
    validate_resume_filename(filename)
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(file_bytes)
    return extract_text_from_docx(file_bytes)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    document = Document(BytesIO(file_bytes))
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    return "\n".join(paragraphs).strip()
