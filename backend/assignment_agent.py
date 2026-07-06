"""Assignment extraction, parsing, and AI content generation."""

import json
import re

from ai_agent import (
    _call_groq,
    _validate_prompt,
    extract_course_subject,
    extract_module_data,
    list_syllabus_module_names,
)

DEFAULT_ASSIGNMENT_TEMPLATE_URL = (
    "https://nxtwave-website-media-files.s3.ap-south-1.amazonaws.com/"
    "placement-happenings/Assignment+-+{assignment_number}.docx?raw=true"
)

_COUNT_WORDS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
    6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
}

ASSIGNMENT_PROMPT_TEMPLATE = """You are an experienced {subject} course instructor evaluating a student's assignment submission (PDF text). Assess whether the student's answers show genuine understanding based on **intended meaning**, not word matching.

**Required Details:**
Project_text: {{project_text}}
actual answer: {{actual_answer}}
User answer: {{user_answer}}

---

### Evaluation Context:

The current evaluation is for **{assessment_title}**.

This assignment covers the following {question_count} questions:

{questions_numbered}

The student submission must meaningfully relate to **{assignment_theme}**.

---

### What each field means:

* **project_text** — the assignment questions (what the student was asked).
* **actual_answer** — the model/reference solution (what a complete correct submission looks like).
* **user_answer** — the student's submitted PDF text (what you are scoring).

---

### MANDATORY PRE-SCORING STEPS (follow in this exact order):

**Step 1 — Module alignment**
Check whether user_answer is primarily about **{assignment_theme}**.
If it mainly discusses a different module (for example: {mismatch_examples}) → assign **0** and stop.

**Step 2 — Question count**
Read project_text and list all {question_count} required questions.
Count how many questions have a **meaningful, substantive answer** in user_answer (not just a heading or one vague sentence).
Record: questions_answered = ___ out of {question_count}.

**Step 3 — Per-question quality**
For each answered question, compare user_answer against actual_answer for that question:
* Is the core concept correct?
* Is the depth reasonable (not empty or off-topic)?
* Are there factual errors?

**Step 4 — Compute score**
Use questions_answered and quality from Steps 2–3. Each question is worth about **{points_per_question} points**.
Base score ≈ questions_answered × {points_per_question}.
Adjust up or down within that range for depth, accuracy, and clarity.
Use any integer from 0 to 100.

---

### Evaluation Purpose:

Compare the **semantic meaning** of user_answer against actual_answer for **{assignment_theme}**.
Different wording is fine if the meaning, concepts, and coverage match.

---

### IMPORTANT GUARANTEE RULE:

If user_answer covers **all {question_count} questions** with correct concepts aligned to actual_answer and **{assignment_theme}**, with no factual errors → assign **100**.

---

### ADDITIONAL OVERRIDE RULES:

* Do NOT penalize a "Conclusion" section.
* Accurate meaning aligned with {assignment_theme} must NOT be penalized for different phrasing.
* Only reduce below 100 for real gaps, errors, missing questions, or wrong module.

---

### Module Mismatch Rule:

If user_answer is primarily about a different assignment topic (not **{assignment_theme}**) → **score = 0**, even if well written.
State clearly in improvement_feedback that the submission does not match **{assignment_theme}**.

---

### Reflection Evaluation Dimensions:

{questions_numbered}

---

### Scoring and Logic:

**0% Rule**
Module mismatch OR no relevant content → score = 0.

**100% Guarantee Rule**
All {question_count} questions answered correctly per actual_answer → score = 100.

**Coverage-based scoring (primary rule)**

* {question_count} questions answered well → ~100
* {question_count_minus_1} questions answered well → ~{score_80}
* {question_count_minus_2} questions answered well → ~{score_60}
* {question_count_minus_3} questions answered well → ~{score_40}
* 1 question answered well → ~{score_20}
* 0 questions answered → 0

**Continuous Scoring Rule (0–100)**

* You MAY use values between the bands (e.g. 35, 47, 73, 86) when quality is between two coverage levels.
* Do NOT give 100 unless all {question_count} questions are substantively answered.
* Do NOT give 0 unless module mismatch or completely irrelevant.

{partial_score_rules}

---

### Feedback Guidelines:

**appreciation_feedback:**
Name specific strengths tied to **{assignment_theme}** and which questions were answered well.

**improvement_feedback:**
Name which question numbers were missing or weak. For module mismatch, say the topic does not match **{assignment_theme}**.

---

### Output Format:

Provide your response in the following valid JSON format:
{{
  "similarity_percentage": _,
  "appreciation_feedback": _,
  "improvement_feedback": _
}}
Do not include any other fields or additional text."""

ASSIGNMENT_LR_CONTENT_TEMPLATE = """What I Understood from Assignment {assignment_number} (2000 Words)
<br>

**Topics Covered**:
{topics_covered}

**Questions to Answer** (answer all {question_count_word} Questions):
{questions_formatted}

> **Submission format:**  
> **[Download Submission Format (.docx)]({submission_template_url})**  
{sample_solution_block}
#### **Instructions**
- **Do not remove or alter the college logo, header, or table format** in the document.  
- **Enter only your personal details** (Name, Registration Number, Class, Section, Term, Year, Subject Name, and Assessment Name) in the table provided.  
- **Do not modify the template structure or alignment.**  
- Once you have completed the document, convert it to PDF format (.pdf) before submission.
- **Save the file** with the naming format:  `StudentName_RegistrationNumber_Assignment.pdf`
- Submit only the PDF file.
"""


def required_module_weeks(assignment_numbers: list[int]) -> list[int]:
    weeks: set[int] = set()
    for n in assignment_numbers:
        weeks.add(2 * n - 1)
        weeks.add(2 * n)
    return sorted(weeks)


def _parse_json_response(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw.strip())


def parse_assignment_documents(
    questions_text: str,
    answers_text: str,
    assignment_numbers: list[int],
) -> dict[int, dict]:
    """Extract per-assignment questions and reference answers from uploaded docs."""
    nums = ", ".join(str(n) for n in assignment_numbers)
    prompt = f"""You are parsing university assignment documents.

Extract content for assignment numbers: {nums}

QUESTIONS DOCUMENT:
{questions_text[:12000]}

ANSWERS DOCUMENT:
{answers_text[:12000]}

For each requested assignment number, extract:
- The exact questions text (numbered list as written) — include EVERY numbered question; do not skip or merge any
- The reference/model answers text (as written in the answers doc)

Return ONLY valid JSON:
{{
  "assignments": {{
    "1": {{
      "questions": "full questions text for assignment 1",
      "reference_answers": "full reference answers for assignment 1"
    }}
  }}
}}

Include only the assignment numbers requested: {nums}.
If an assignment is labeled "Assessment 3" treat it as assignment 3.
"""
    raw = _call_groq(prompt, max_tokens=4000)
    data = _parse_json_response(raw)
    parsed = {}
    for key, block in data.get("assignments", {}).items():
        num = int(key)
        if num in assignment_numbers:
            parsed[num] = {
                "questions": str(block.get("questions", "")).strip(),
                "reference_answers": str(
                    block.get("reference_answers", block.get("answers", ""))
                ).strip(),
            }
    missing = [n for n in assignment_numbers if n not in parsed]
    if missing:
        raise ValueError(
            f"Could not find content for assignment(s): {missing}. "
            "Check that questions and answers docs label assignments clearly."
        )
    for n, block in parsed.items():
        raw_section = _extract_assignment_section(questions_text, n)
        items = _best_question_items(block["questions"], raw_section)
        if items:
            block["questions"] = _rebuild_questions_text(items)
        if len(block["questions"]) < 20:
            raise ValueError(f"Assignment {n}: questions text too short or missing")
        if len(items) < _count_numbered_question_markers(raw_section) and _count_numbered_question_markers(raw_section) >= 2:
            raise ValueError(
                f"Assignment {n}: expected {_count_numbered_question_markers(raw_section)} "
                f"questions but parsed {len(items)}. Check question numbering in the PDF."
            )
        if len(block["reference_answers"]) < 20:
            raise ValueError(f"Assignment {n}: reference answers too short or missing")
    return parsed


def derive_course_context_from_module_texts(
    module_texts: dict[int, str],
) -> tuple[str, list[str]]:
    """Course subject and module names from uploaded module PDFs/DOCX only."""
    combined = "\n\n".join(module_texts[w] for w in sorted(module_texts))
    course_subject = extract_course_subject(combined)

    module_names: list[str] = []
    seen: set[str] = set()
    for week in sorted(module_texts):
        mod = extract_module_data(module_texts[week], week)
        name = str(mod.get("module_name", "")).strip()
        if name and name.lower() not in seen:
            module_names.append(name)
            seen.add(name.lower())

    if not course_subject:
        first_week = min(module_texts)
        course_subject = extract_module_data(module_texts[first_week], first_week).get(
            "subject_name", ""
        )

    return str(course_subject or "").strip(), module_names


def extract_assignment_modules(
    module_texts: dict[int, str],
    assignment_number: int,
    syllabus_text: str | None = None,
    course_subject: str | None = None,
    all_module_names: list[str] | None = None,
) -> dict:
    """Assignment N covers modules (2N-1) and (2N)."""
    week_a = 2 * assignment_number - 1
    week_b = 2 * assignment_number
    if week_a not in module_texts or week_b not in module_texts:
        raise ValueError(
            f"Assignment {assignment_number} needs module content for "
            f"weeks {week_a} and {week_b} (upload one PDF/DOCX per module)"
        )

    if syllabus_text:
        mod_a = extract_module_data(syllabus_text, week_a)
        mod_b = extract_module_data(syllabus_text, week_b)
        pdf_a = module_texts.get(week_a, "")
        pdf_b = module_texts.get(week_b, "")
        if len(pdf_a) > len(mod_a.get("module_raw_text", "")):
            mod_a["module_raw_text"] = pdf_a
        if len(pdf_b) > len(mod_b.get("module_raw_text", "")):
            mod_b["module_raw_text"] = pdf_b
        resolved_subject = course_subject or extract_course_subject(syllabus_text)
        module_names = all_module_names or list_syllabus_module_names(syllabus_text)
    else:
        mod_a = extract_module_data(module_texts[week_a], week_a)
        mod_b = extract_module_data(module_texts[week_b], week_b)
        if course_subject or all_module_names:
            resolved_subject = course_subject or mod_a.get("subject_name", "")
            module_names = all_module_names or []
        else:
            resolved_subject, module_names = derive_course_context_from_module_texts(
                module_texts
            )

    current_names = {mod_a["module_name"].lower(), mod_b["module_name"].lower()}
    other_module_names = [
        name
        for name in module_names
        if name.lower() not in current_names
    ]

    return {
        "subject_name": resolved_subject or mod_a.get("subject_name", ""),
        "course_subject": resolved_subject or mod_a.get("subject_name", ""),
        "assignment_number": assignment_number,
        "other_module_names": other_module_names,
        "module_a": {
            "week": week_a,
            "module_number": mod_a["module_number"],
            "module_name": mod_a["module_name"],
            "module_raw_text": mod_a.get("module_raw_text", ""),
            "scope_keywords": mod_a.get("scope_keywords", []),
        },
        "module_b": {
            "week": week_b,
            "module_number": mod_b["module_number"],
            "module_name": mod_b["module_name"],
            "module_raw_text": mod_b.get("module_raw_text", ""),
            "scope_keywords": mod_b.get("scope_keywords", []),
        },
    }


def _sample_solution_block(sample_solution_url: str | None) -> str:
    if not sample_solution_url or not sample_solution_url.strip():
        return "\n"
    url = sample_solution_url.strip()
    return f"\n> **Sample Solution Format**  \n> [Sample Solution]({url})\n\n\n"


def _default_template_url(assignment_number: int) -> str:
    return DEFAULT_ASSIGNMENT_TEMPLATE_URL.format(assignment_number=assignment_number)


def _question_count_word(count: int) -> str:
    return _COUNT_WORDS.get(count, str(count))


def _build_assignment_topics_covered(extracted: dict, questions_text: str) -> str:
    """Bullet list for Topics Covered + Key Themes (platform-style)."""
    mod_a = extracted["module_a"]
    mod_b = extracted["module_b"]
    prompt = f"""Write the "Topics Covered" section for Assignment {extracted['assignment_number']}.

MODULE 1 — {mod_a['module_number']}: {mod_a['module_name']}
{mod_a.get('module_raw_text', '')[:3000]}

MODULE 2 — {mod_b['module_number']}: {mod_b['module_name']}
{mod_b.get('module_raw_text', '')[:3000]}

ASSIGNMENT QUESTIONS:
{questions_text[:2000]}

Output EXACTLY two markdown bullet lines:

- **{{Area title combining both modules}}**: {{comma-separated specific topics, people, places, or concepts}}
- **Key Themes**: {{comma-separated key themes}}

Example:
- **Indian Monuments and Architectural Heritage**: Sanchi Stupa, Ajanta Caves, Konark Sun Temple, Taj Mahal, Mahabalipuram, Red Fort
- **Key Themes**: Architectural and cultural significance, artistic features and historical importance, engineering excellence, heritage value, ancient Indian engineering techniques

Return only those two bullet lines.
"""
    raw = _call_groq(prompt, max_tokens=500)
    raw = re.sub(r"^```[^\n]*\n", "", raw.strip())
    raw = re.sub(r"\n?```$", "", raw)
    lines = []
    for ln in raw.strip().splitlines():
        ln = ln.strip()
        if not ln:
            continue
        ln = re.sub(r"^→\s*", "", ln)
        if not ln.startswith("- "):
            ln = f"- {ln.lstrip('-* ')}"
        lines.append(ln)
    if len(lines) >= 2:
        return "\n".join(lines[:2]) + "\n"
    return raw.strip() + "\n"


_QUESTION_VERB = (
    r"(?:Explain|Describe|Discuss|Write|How|What|Why|List|Define|Compare|Analyze|Evaluate)"
)


def _normalize_question_text(text: str) -> str:
    """Strip headers and insert line breaks before inline question numbers."""
    text = text.strip()
    text = re.sub(
        r"^(?:IHC\s+)?(?:Assignment|Assessment)\s+Questions?\s*$",
        "",
        text,
        flags=re.I | re.MULTILINE,
    )
    text = re.sub(
        r"^(?:Assignment|Assessment)\s+\d+[^\n]*",
        "",
        text,
        flags=re.I | re.MULTILINE,
    )
    text = re.sub(r"^Questions?\s*:?\s*$", "", text, flags=re.I | re.MULTILINE)
    # "Caves.3.Write" or "Caves. 3. Write" — break before embedded question numbers
    text = re.sub(
        rf"(?<=[.!?])\s*(\d{{1,2}})[\.\)]\s*",
        r"\n\1. ",
        text,
    )
    # "text 2. Describe" — space-separated inline numbers
    text = re.sub(
        r"(?<=\S)\s+(?=\d{1,2}[\.\)]\s*\S)",
        "\n",
        text,
    )
    return text.strip()


def _count_numbered_question_markers(text: str) -> int:
    """Count distinct question numbers like '1.' or '2.Describe' (space optional)."""
    normalized = _normalize_question_text(text)
    nums = re.findall(
        r"(?:^|\n)\s*(\d{1,2})[\.\)](?=\s*\S)",
        normalized,
        re.MULTILINE,
    )
    if not nums:
        nums = re.findall(r"(?<=[\s\n])(\d{1,2})[\.\)](?=\s*\S)", normalized)
    return len(set(int(n) for n in nums))


def _looks_like_new_question(line: str) -> bool:
    """Detect a new question line when PDF drops the number (e.g. starts with Write/Describe)."""
    line = line.strip()
    if not line or re.match(r"^\d{1,2}[\.\)]", line):
        return False
    return bool(
        re.match(rf"^{_QUESTION_VERB}\b", line, re.I) and len(line.split()) >= 5
    )


def _split_merged_question_body(text: str) -> list[str]:
    """Split one item that accidentally contains multiple questions."""
    parts = re.split(
        rf"(?<=[.!?])\s+(?={_QUESTION_VERB}\b)",
        text.strip(),
        flags=re.I,
    )
    parts = [p.strip() for p in parts if p.strip()]
    return parts if len(parts) > 1 else [text.strip()]


def _expand_merged_items(items: list[str]) -> list[str]:
    expanded: list[str] = []
    for item in items:
        expanded.extend(_split_merged_question_body(item))
    return expanded


def _extract_assignment_section(full_text: str, assignment_number: int) -> str:
    """Pull the text block for one assignment from a combined questions document."""
    header = rf"(?:Assignment|Assessment)\s*0*{assignment_number}\b[^\n]*"
    m = re.search(header, full_text, re.I)
    if not m:
        return full_text.strip()

    start = m.end()
    next_m = re.search(
        r"(?:Assignment|Assessment)\s*0*\d+\b",
        full_text[start:],
        re.I,
    )
    end = start + next_m.start() if next_m else len(full_text)
    return full_text[start:end].strip()


def _extract_question_items(questions_text: str) -> list[str]:
    """Pull each numbered question; handles PDF line breaks and inline numbering."""
    text = _normalize_question_text(questions_text)
    if not text:
        return []

    items: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if re.match(r"^(?:Assignment|Assessment)\s+\d+", line, re.I):
            continue
        m = re.match(r"^(\d{1,2})[\.\)]\s*(.+)$", line)
        if m:
            items.append(m.group(2).strip())
        elif items:
            if _looks_like_new_question(line) and items[-1].rstrip().endswith((".", "!", "?")):
                items.append(line)
            else:
                items[-1] = f"{items[-1]} {line}".strip()

    items = [q for q in items if q]
    marker_count = _count_numbered_question_markers(questions_text)

    if not items or (marker_count > len(items)):
        items = []
        flat = re.sub(r"\s+", " ", text.replace("\n", " "))
        flat = re.sub(r"(?<=\S)\s+(?=\d{1,2}[\.\)]\s*\S)", " ||| ", flat)
        for chunk in flat.split(" ||| "):
            chunk = chunk.strip()
            if not chunk:
                continue
            m = re.match(r"^\d{1,2}[\.\)]\s*(.+)$", chunk)
            if m:
                items.append(m.group(1).strip())
        items = [q for q in items if q]

    items = _expand_merged_items(items)
    return items


def _rebuild_questions_text(items: list[str]) -> str:
    return "\n".join(f"{i}. {q}" for i, q in enumerate(items, 1))


def _best_question_items(groq_text: str, raw_section: str) -> list[str]:
    """Prefer whichever source yields the most complete numbered question list."""
    candidates: list[tuple[int, int, list[str]]] = []
    for source in (raw_section, groq_text):
        if not source.strip():
            continue
        items = _extract_question_items(source)
        marker_count = _count_numbered_question_markers(source)
        score = max(len(items), marker_count)
        candidates.append((score, len(items), items))

    if not candidates:
        return []

    candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return candidates[0][2]


def _format_questions_list(questions_text: str) -> str:
    """One numbered question per line: `1. Question text`"""
    items = _extract_question_items(questions_text)
    if not items:
        return f"1. {questions_text.strip()}"
    return "\n".join(f"{i}. {q}" for i, q in enumerate(items, 1))


def _extract_answer_sections(reference_text: str) -> list[str]:
    """Split a numbered answers blob into one section per answer."""
    text = reference_text.strip()
    text = re.sub(r"^Assignment\s+\d+\s*", "", text, flags=re.I | re.MULTILINE)
    text = re.sub(r"\s+", " ", text.replace("\n", " "))
    chunks = re.split(r"\s+(?=\d+[\.\)]\s)", text)
    sections: list[str] = []
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        m = re.match(r"\d+[\.\)]\s*(.+)$", chunk, re.DOTALL)
        if m:
            sections.append(m.group(1).strip())
        elif not sections:
            sections.append(chunk)
    return sections


def _strip_question_prefix(body: str, question: str) -> str:
    """Remove repeated question text from the start of an answer paragraph."""
    body = body.strip()
    q = question.strip().rstrip(".")
    for prefix in (question.strip(), q, q + "."):
        if body.lower().startswith(prefix.lower()):
            return body[len(prefix) :].lstrip(" .")
    return body


def _format_model_answer(questions_text: str, reference_text: str) -> str:
    """
    Format model answers with numbered questions and a blank line before each answer body.
    """
    questions = _extract_question_items(questions_text)
    answer_sections = _extract_answer_sections(reference_text)

    if not answer_sections and reference_text.strip():
        answer_sections = [reference_text.strip()]

    if not questions and answer_sections:
        return "\n\n".join(
            f"{i}. {section}" for i, section in enumerate(answer_sections, 1)
        )

    blocks: list[str] = []
    for i, question in enumerate(questions):
        answer = answer_sections[i] if i < len(answer_sections) else ""
        answer = _strip_question_prefix(answer, question) if answer else ""
        if answer:
            blocks.append(f"{i + 1}. {question}\n\n{answer}")
        else:
            blocks.append(f"{i + 1}. {question}")

    if not blocks:
        return reference_text.strip()

    return "\n\n".join(blocks)


def _shorten_question_label(question: str) -> str:
    """Short label for prompt (matches working portal style)."""
    q = question.strip().rstrip(".")
    for pattern in (
        r"^Explain the\s+",
        r"^Explain\s+",
        r"^Describe the\s+",
        r"^Describe\s+",
        r"^Discuss the\s+",
        r"^Discuss\s+",
        r"^Write an essay on the\s+",
        r"^Write an essay on\s+",
        r"^Write about the\s+",
    ):
        q = re.sub(pattern, "", q, flags=re.I).strip()
    if q:
        q = q[0].upper() + q[1:]
    return q


def _format_questions_short_for_prompt(questions_text: str) -> str:
    """Short numbered questions for evaluation prompt."""
    items = _extract_question_items(questions_text)
    if not items:
        return f"1. {_shorten_question_label(questions_text)}"
    return "\n".join(
        f"{i}. {_shorten_question_label(q)}" for i, q in enumerate(items, 1)
    )


def _build_assignment_theme(extracted: dict, questions_text: str) -> str:
    """Focused theme phrase (e.g. 'Indian Monuments and Architectural Heritage')."""
    ma = extracted["module_a"]["module_name"]
    mb = extracted["module_b"]["module_name"]
    prompt = f"""Write ONE short assignment theme title (4-8 words) for a university reflective assignment.
It must be a single focused topic — do NOT join both module names with 'and'.
Example output: Indian Monuments and Architectural Heritage

MODULE 1: {ma}
MODULE 2: {mb}

QUESTIONS:
{questions_text[:1000]}

Output only the theme phrase."""
    raw = _call_groq(prompt, max_tokens=60).strip().strip('"').strip("'")
    if raw and len(raw) < 120:
        return raw
    return ma if len(ma) <= len(mb) else mb


def _resolve_subject_name(extracted: dict) -> str:
    """Use course name from syllabus, not a single module title."""
    course = (extracted.get("course_subject") or extracted.get("subject_name") or "").strip()
    if course:
        return course
    mod_a = extracted["module_a"]["module_name"]
    mod_b = extracted["module_b"]["module_name"]
    return mod_a if len(mod_a) <= len(mod_b) else mod_b


def _theme_from_topics_covered(topics_covered: str) -> str | None:
    m = re.search(r"\*\*([^*]+)\*\*", topics_covered)
    if m:
        title = m.group(1).strip()
        if title and len(title) < 120:
            return title
    return None


def _assignment_theme_from_questions(questions_text: str) -> str | None:
    """Keyword fallback when AI theme generation is unreliable."""
    items = _extract_question_items(questions_text)
    text = " ".join(items).lower()
    if any(w in text for w in ("festival", "ritual", "tradition", "custom")):
        return "Indian Festivals, Rituals, and Traditions"
    if any(
        w in text
        for w in (
            "monument",
            "stupa",
            "ajanta",
            "konark",
            "taj mahal",
            "mahabalipuram",
            "red fort",
            "architectural heritage",
        )
    ):
        return "Indian Monuments and Architectural Heritage"
    if any(w in text for w in ("music", "dance", "ragas", "classical")):
        return "Traditional Indian Music and Dance"
    return None


def _resolve_assignment_theme(
    extracted: dict,
    questions_text: str,
    topics_covered: str,
) -> str:
    """Pick one focused theme from syllabus modules, topics, and questions."""
    for candidate in (
        _theme_from_topics_covered(topics_covered),
        _assignment_theme_from_questions(questions_text),
    ):
        if candidate:
            return candidate
    return _build_assignment_theme(extracted, questions_text)


def _build_partial_score_rules(question_count: int) -> str:
    """Fixed score bands when exact question-count coverage is clear."""
    if question_count == 5:
        return """**20% Rule** — Only 1 of 5 questions answered with meaningful content → score **20**.

**40% Rule** — Only 2 of 5 questions answered → score **40**.

**60% Rule** — Only 3 of 5 questions answered → score **60**.

**80% Rule** — Only 4 of 5 questions answered → score **80**.

Use intermediate scores (e.g. 35, 55, 75) when answers are partial or weak within a band."""
    step = 100 // max(question_count, 1)
    rules: list[str] = []
    for i in range(1, question_count):
        pct = step * i
        q_word = _question_count_word(i)
        q_label = "question" if i == 1 else "questions"
        rules.append(
            f"**{pct}% Rule** — Only {q_word} {q_label} answered with meaningful content "
            f"→ score **{pct}**."
        )
    rules.append(
        "Use intermediate scores when answers are partial or weak within a band."
    )
    return "\n\n".join(rules)


def _count_questions(questions_text: str) -> int:
    items = _extract_question_items(questions_text)
    return max(len(items), 1)




def _format_questions_numbered_for_prompt(questions_text: str) -> str:
    """Numbered questions for evaluation prompt (portal style)."""
    items = _extract_question_items(questions_text)
    if not items:
        return f"1.  {questions_text.strip()}"
    return "\n".join(f"{i}.  {q}" for i, q in enumerate(items, 1))


_OTHER_MODULE_HINTS = [
    "Indian Monuments and Architectural Heritage",
    "Indian Festivals, Rituals, and Traditions",
    "Traditional Indian Music and Dance",
    "modern Indian scientists",
    "traditional crafts and folk art",
]


def _mismatch_module_examples(
    assignment_theme: str,
    other_module_names: list[str] | None = None,
) -> str:
    """Other modules/topics from the syllabus that should trigger a mismatch score."""
    theme_l = assignment_theme.lower()
    picked: list[str] = []
    for name in other_module_names or []:
        name = name.strip()
        if not name:
            continue
        name_l = name.lower()
        if name_l in theme_l or theme_l in name_l:
            continue
        picked.append(name)
        if len(picked) >= 3:
            break
    if not picked:
        for hint in _OTHER_MODULE_HINTS:
            hint_l = hint.lower()
            if hint_l in theme_l or theme_l in hint_l:
                continue
            picked.append(hint)
            if len(picked) >= 3:
                break
    if not picked:
        return "unrelated subject topics"
    if len(picked) == 1:
        return picked[0]
    return ", ".join(picked[:-1]) + f", or {picked[-1]}"


def generate_assignment_content(
    extracted: dict,
    assignment_block: dict,
    template_doc_url: str | None = None,
    sample_solution_url: str | None = None,
) -> dict:
    """Build prompt, learning resource content, and model answer for one assignment."""
    n = extracted["assignment_number"]
    questions = assignment_block["questions"]
    reference = assignment_block["reference_answers"]
    subject = _resolve_subject_name(extracted)
    template_url = template_doc_url or _default_template_url(n)
    topics_covered = _build_assignment_topics_covered(extracted, questions)
    questions_formatted = _format_questions_list(questions)
    question_count = _count_questions(questions)
    question_count_word = _question_count_word(question_count)
    formatted_reference = _format_model_answer(questions, reference)

    assignment_theme = _resolve_assignment_theme(extracted, questions, topics_covered)
    assessment_title = f"{subject} – Assessment {n}: {assignment_theme}"
    questions_numbered = _format_questions_short_for_prompt(questions)
    partial_score_rules = _build_partial_score_rules(question_count)
    points_per_question = 100 // max(question_count, 1)

    prompt = ASSIGNMENT_PROMPT_TEMPLATE.format(
        subject=subject,
        assessment_title=assessment_title,
        assignment_theme=assignment_theme,
        questions_numbered=questions_numbered,
        question_count=question_count,
        question_count_word=question_count_word,
        points_per_question=points_per_question,
        question_count_minus_1=max(question_count - 1, 0),
        question_count_minus_2=max(question_count - 2, 0),
        question_count_minus_3=max(question_count - 3, 0),
        score_80=points_per_question * max(question_count - 1, 0),
        score_60=points_per_question * max(question_count - 2, 0),
        score_40=points_per_question * max(question_count - 3, 0),
        score_20=points_per_question,
        mismatch_examples=_mismatch_module_examples(
            assignment_theme,
            extracted.get("other_module_names"),
        ),
        partial_score_rules=partial_score_rules,
    )
    _validate_prompt(prompt, "ASSIGNMENT_PROMPT")

    lr_content = ASSIGNMENT_LR_CONTENT_TEMPLATE.format(
        assignment_number=n,
        topics_covered=topics_covered,
        question_count_word=question_count_word,
        questions_formatted=questions_formatted,
        submission_template_url=template_url,
        sample_solution_block=_sample_solution_block(sample_solution_url),
    )

    # Build model answer with clear gaps between each numbered response
    if len(formatted_reference) >= 200:
        model_answer = formatted_reference
    else:
        enrich_prompt = f"""Write complete model answers for {subject} Assignment {n}.

Use EXACTLY this format — numbered question, blank line, then answer paragraph.
Leave ONE blank line between each answer block.

QUESTIONS:
{questions}

REFERENCE MATERIAL:
{reference}

FORMAT EXAMPLE:
1. First question text here

Answer paragraph for question 1...

2. Second question text here

Answer paragraph for question 2...
"""
        model_answer = _call_groq(enrich_prompt, max_tokens=4000)
        if "\n\n" not in model_answer or model_answer.count("\n\n") < 2:
            model_answer = _format_model_answer(questions, model_answer)

    return {
        "prompt": prompt,
        "lr_content": lr_content,
        "model_answer": model_answer,
        "questions": questions,
        "reference_answers": formatted_reference,
    }
