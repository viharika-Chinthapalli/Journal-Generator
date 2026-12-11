from docx import Document
import io
import re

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


QUESTION_PAPER_HINTS = (
    r"\bquestion\s+paper\b",
    r"\binstructions\s+to\s+(?:the\s+)?candidates?\b",
    r"\banswer\s+(?:any|all|the\s+following)\b",
    r"\b(?:max(?:imum)?|total)\s*marks\b",
    r"\bmarks\s*:\s*\d+\b",
    r"\btime\s*(?:allowed|allotted)\b",
    r"\bduration\s*:\s*\d+",
    r"\bchoose\s+the\s+correct\b",
    r"\bfill\s+in\s+the\s+blanks?\b",
    r"\btrue\s+or\s+false\b",
    r"\b(?:q\.?\s*\d+|question\s+\d+)\b",
    r"\bsection\s+[a-d]\b",
)

SYLLABUS_HINTS = (
    r"\bcourse\s+(?:description|objectives?|outcomes?|syllabus|code|title)\b",
    r"\bcourse\s+pre-?requisites?\b",
    r"\bmodule\s*[-:]?\s*(?:i{1,3}|iv|v|vi{0,3}|ix|x|\d+)\b",
    r"\bweek\s*[-:]?\s*\d+\b",
    r"\bunits?\s*[-:]?\s*(?:i{1,3}|iv|v|vi{0,3}|ix|x|\d+)\b",
    r"\blearning\s+outcomes?\b",
    r"\bschool\s+of\b",
    r"\bsyllabus\b",
    r"\blaboratory\b",
    r"\bprescribed\s+(?:text\s*)?books?\b",
    r"\breference\s+books?\b",
    r"\bcredits?\b",
)

QUESTION_PAPER_MESSAGE = (
    "This looks like a question / exam paper, not a course syllabus. "
    "Upload the weekly module or BOS syllabus (.docx or .pdf). "
    "Use the Assignments flow for questions and answers files."
)

NOT_SYLLABUS_MESSAGE = (
    "This file is not a course syllabus. "
    "Upload a module or BOS syllabus (.docx or .pdf) that includes course and module content. "
    "Do not upload assignments, resumes, invoices, notes, or other documents."
)


def _count_hints(text: str, patterns: tuple[str, ...]) -> int:
    blob = text.lower()
    return sum(1 for p in patterns if re.search(p, blob, re.I))


def looks_like_question_paper(text: str) -> bool:
    """True when the document is an exam/Q-paper rather than a course syllabus."""
    q_hits = _count_hints(text, QUESTION_PAPER_HINTS)
    s_hits = _count_hints(text, SYLLABUS_HINTS)
    blob = text.lower()
    strong_exam = bool(
        re.search(r"\bquestion\s+paper\b", blob)
        or re.search(r"\binstructions\s+to\s+(?:the\s+)?candidates?\b", blob)
    )
    numbered_qs = len(re.findall(r"\b(?:q\.?\s*\d+|question\s+\d+)\b", blob, re.I))
    if strong_exam and s_hits <= 2:
        return True
    if numbered_qs >= 3 and s_hits <= 1:
        return True
    if q_hits >= 3 and s_hits <= 1:
        return True
    return False


def looks_like_course_syllabus(text: str) -> bool:
    """True when the document has course/module syllabus structure."""
    s_hits = _count_hints(text, SYLLABUS_HINTS)
    blob = text.lower()
    module_headings = len(
        re.findall(r"\bmodule\s*[-:]?\s*(?:i{1,3}|iv|v|vi{0,3}|ix|x|\d+)\b", blob, re.I)
    )
    has_module = bool(re.search(r"\bmodules?\b", blob))
    has_week = bool(re.search(r"\bweek\s*[-:]?\s*\d+\b", blob))
    has_unit = bool(re.search(r"\bunits?\s*[-:]?\s*(?:i{1,3}|iv|v|vi{0,3}|ix|x|\d+)\b", blob, re.I))
    has_course = bool(re.search(r"\bcourse\b", blob))
    if s_hits >= 2:
        return True
    if module_headings >= 2:
        return True
    if has_module and (has_week or has_course or has_unit):
        return True
    if has_week and has_course:
        return True
    return False


def ensure_course_syllabus(text: str) -> None:
    """Raise ValueError if the upload is not a usable course syllabus."""
    if looks_like_question_paper(text):
        raise ValueError(QUESTION_PAPER_MESSAGE)
    if not looks_like_course_syllabus(text):
        raise ValueError(NOT_SYLLABUS_MESSAGE)


def parse_syllabus(filename: str, file_bytes: bytes) -> str:
    """Parse document upload (.docx or .pdf)."""
    ext = _extension(filename)
    try:
        if ext == ".docx":
            return parse_docx(file_bytes)
        if ext == ".pdf":
            return parse_pdf(file_bytes)
    except Exception:
        raise ValueError(
            "This file could not be read as a syllabus. Upload a valid .docx or .pdf course syllabus."
        )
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
