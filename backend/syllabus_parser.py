from docx import Document
import io

from pypdf import PdfReader

SYLLABUS_EXTENSIONS = (".docx", ".pdf")


def _extension(filename: str) -> str:
    if not filename:
        return ""
    return filename[filename.rfind(".") :].lower()


def is_syllabus_file(filename: str) -> bool:
    return _extension(filename) in SYLLABUS_EXTENSIONS


def parse_docx(file_bytes: bytes) -> str:
    """Extract full text from a .docx file bytes."""
    doc = Document(io.BytesIO(file_bytes))
    lines = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)
    return "\n".join(lines)


def parse_pdf(file_bytes: bytes) -> str:
    """Extract full text from a PDF file bytes."""
    reader = PdfReader(io.BytesIO(file_bytes))
    lines = []
    for page in reader.pages:
        text = (page.extract_text() or "").strip()
        if text:
            lines.append(text)
    return "\n".join(lines)


def parse_syllabus(filename: str, file_bytes: bytes) -> str:
    """Parse document upload (.docx or .pdf)."""
    ext = _extension(filename)
    if ext == ".docx":
        return parse_docx(file_bytes)
    if ext == ".pdf":
        return parse_pdf(file_bytes)
    raise ValueError("File must be a .docx or .pdf")


parse_document = parse_syllabus


def parse_docx_path(path: str) -> str:
    """Extract full text from a .docx file path."""
    doc = Document(path)
    lines = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)
    return "\n".join(lines)
