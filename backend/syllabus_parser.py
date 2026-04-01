from docx import Document
import io


def parse_docx(file_bytes: bytes) -> str:
    """Extract full text from a .docx file bytes."""
    doc = Document(io.BytesIO(file_bytes))
    lines = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)
    return "\n".join(lines)


def parse_docx_path(path: str) -> str:
    """Extract full text from a .docx file path."""
    doc = Document(path)
    lines = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)
    return "\n".join(lines)
