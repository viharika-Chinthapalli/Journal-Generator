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
from llm_client import parse_llm_json

DEFAULT_ASSIGNMENT_TEMPLATE_URL = (
    "https://nxtwave-website-media-files.s3.ap-south-1.amazonaws.com/"
    "placement-happenings/Assignment+-+{assignment_number}.docx?raw=true"
)

_COUNT_WORDS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
    6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
}

# Fixed blocks — concatenated as-is (NOT passed through .format()).
# Use single braces here so the portal sees {project_text} / { ... } JSON.
# (Double braces are only for strings that go through Python .format().)
ASSIGNMENT_PROMPT_REQUIRED_DETAILS = """**Required Details:**
Project_text: {project_text}
actual answer: {actual_answer}
User answer: {user_answer}"""

ASSIGNMENT_PROMPT_OUTPUT_FORMAT = """### Output Format:

Provide your response in the following valid JSON format:
{
  "similarity_percentage": _,
  "appreciation_feedback": _,
  "improvement_feedback": _
}
Do not include any other fields or additional text."""

ASSIGNMENT_PROMPT_PREFIX = """You are an experienced {subject} course instructor evaluating a student's reflective response for a specific assignment in the course. Each assignment explores distinct concepts, and you must assess whether the student's answers show genuine understanding, emotional engagement, and learning insight — based on the intended meaning, not just matching words."""

ASSIGNMENT_PROMPT_MIDDLE = """---

### Evaluation Context:

The current evaluation is for the subject **{assessment_title}**.

This assignment covers the following key questions and concepts:

{questions_numbered}

You must use this module context to interpret what the student was reflecting on. Their reflection should meaningfully relate to **{assignment_theme}**.

---

### Module Context:

{module_context}

---

### Evaluation Purpose:

Your goal is to evaluate how semantically similar the student's reflection (user_answer) is to the ideal reflection (actual_answer) for the given assignment (project_text). Both answers might use different phrasing, vocabulary, or sentence structure — but you must compare the depth of meaning, intent, and understanding.

In addition to analyzing the project_text, actual_answer, and user_answer, you must also reference the **Module Context section** above to ensure the student's reflection meaningfully aligns with the topics, learning objectives, and key concepts defined for this module.

Assign a **similarity score (1–100)** that reflects how well the student's answer aligns conceptually with both the expected reflection and the specified module context, even if the wording differs.

---

### IMPORTANT GUARANTEE RULE:

If the student's reflection fully covers the correct topics of **{assignment_theme}**, includes all {question_count} Questions, and contains **NO conceptual mistakes**, then you **MUST assign 100 without any deductions**.

---

### ADDITIONAL OVERRIDE RULES:

* Do NOT penalize the presence of a "Conclusion" section.
* If the student's meaning is accurate and clearly aligned with {assignment_theme}, phrasing differences must NOT lower the score.
* If the student's reflection is complete, structured, accurate, and **all {question_count} questions are substantively answered**, similarity score must be 100.
* Only assign less than 100 when one or more questions are missing, weak, blank, off-topic, or contain factual errors.
* Never give 100 if any of the {question_count} required questions is unanswered.

---

### Important Module Alignment Rule:

Before assigning the score, check if the user_answer reflects content from a different module (for example: {mismatch_examples}). If the reflection primarily discusses unrelated topics not included in **{assignment_theme}**, it should be considered a module mismatch.

Assign a score of **0**, even if the reflection is well written. Clearly state in the feedback that the reflection does not match the intended **{assignment_theme}** content, and encourage the student to focus on correct {assignment_theme} future reflections.

---

### Reflection Evaluation Dimensions:

Evaluate the student's answer using the key reflection areas, checking for meaning and conceptual completeness:

{questions_numbered}

---

### How to count answered questions (do this BEFORE scoring):

For each of the {question_count} required questions above, check user_answer:
* **Answered = yes** only if there is a dedicated answer for that question (numbered section or clear heading) with meaningful on-topic content (not blank, not just the question repeated, not one vague sentence).
* **Answered = no** if missing, blank, off-topic, or only mentioned in passing inside another answer.

`questions_answered` = number of questions marked yes (0 to {question_count}).

Empty / whitespace-only / "N/A" / headers-only user_answer → questions_answered = 0 → score = 0.

---

### Scoring and Logic:

**Module Mismatch Rule**
If the reflection discusses another module ({mismatch_examples}) → score = **0**

**0% Correct Solution Rule**
If the student intentionally provides a 0% correct reflection (explicitly stating they learned nothing, understood nothing, applied nothing) OR presents no concepts related to **{assignment_theme}**, OR questions_answered = 0 → score = **0**

**100% Guarantee Rule**
If all **{assignment_theme}** topics + all {question_count} Questions answered + no mistakes → score = **100**.
If all {question_count} Questions are NOT answered, strictly follow the fixed scores below based on questions_answered.

{partial_score_rules}

**Incorrect Understanding Rule**
If the student's reflection clearly indicates fundamental misunderstanding of **{assignment_theme}** (not merely incomplete) → score = **0**

---

### Feedback Guidelines:

**appreciation_feedback:**
Acknowledge specific strong points — correct technical understanding of a process, method, application, or principle clearly tied to **{assignment_theme}**.

**improvement_feedback:**
Give one specific suggestion tied to **{assignment_theme}**, explicitly name which questions were not addressed. If there was a module mismatch, state that clearly here instead.

---"""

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
    data = parse_llm_json(raw, "Assignment document parse")
    if not isinstance(data, dict):
        raise ValueError("Assignment parse expected a JSON object")
    return data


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
        marker_count = max(
            _count_numbered_question_markers(raw_section),
            _count_numbered_question_markers(block["questions"]),
        )
        parsed_count = len(_extract_question_items(block["questions"]))
        if len(block["questions"]) < 20:
            raise ValueError(f"Assignment {n}: questions text too short or missing")
        if marker_count >= 2 and parsed_count < marker_count:
            raise ValueError(
                f"Assignment {n}: expected {marker_count} questions but parsed "
                f"{parsed_count}. Check question numbering in the questions PDF/DOCX."
            )
        # Prefer marker count when slightly higher (PDF merge) — pad note into questions text
        if marker_count > parsed_count >= 1:
            block["questions"] = (
                block["questions"].rstrip()
                + f"\n\n[Evaluator note: {marker_count} numbered questions expected.]"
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


# Non-overlapping bands for 5-question assignments (low, high, anchor).
# Gaps between bands prevent 3/5 and 4/5 from receiving the same score.
_FIVE_QUESTION_BANDS: dict[int, tuple[int, int, int]] = {
    5: (95, 100, 100),
    4: (75, 85, 80),
    3: (55, 65, 60),
    2: (35, 45, 40),
    1: (15, 25, 20),
    0: (0, 0, 0),
}


def _build_scoring_formula(question_count: int) -> str:
    """Deterministic base score from questions answered."""
    if question_count == 5:
        return """```
base_score = questions_answered × 20
similarity_percentage = base_score
```

| questions_answered | base_score | final score |
|--------------------|------------|-------------|
| 5 | **100** | **100** |
| 4 | **80** | **80** |
| 3 | **60** | **60** |
| 2 | **40** | **40** |
| 1 | **20** | **20** |
| 0 | **0** | **0** |

**Examples:** 4 answer blocks → **80** (not 60). 2 answer blocks → **40** (not 60)."""
    step = max(100 // question_count, 1)
    lines = [
        f"```\nbase_score = questions_answered × {step}\n"
        f"similarity_percentage = base_score (then ±5 for quality)\n```\n",
        "| questions_answered | base_score |",
        "|--------------------|------------|",
    ]
    for answered in range(question_count, -1, -1):
        base = min(100, answered * step)
        lines.append(f"| {answered} | **{base}** |")
    return "\n".join(lines)


def _build_forbidden_scores(question_count: int) -> str:
    """Explicit wrong scores the model keeps assigning."""
    if question_count != 5:
        return ""
    return """### Forbidden scores (do NOT assign these):

| questions_answered | WRONG scores (forbidden) |
|--------------------|--------------------------|
| 4/5 | **60**, 65, 70, 55, 100 |
| 3/5 | **80**, 85, 75, 100 |
| 2/5 | **60**, 80, 55, 100 |
| 1/5 | **40**, **60**, 80, 100 |

**Rule:** Use exact mapping only: 5→100, 4→80, 3→60, 2→40, 1→20, 0→0."""


def _build_hard_cap_table(question_count: int) -> str:
    """Explicit min/max scores — bands must not overlap across question counts."""
    lines = [
        "| questions_answered | MIN | TARGET (anchor) | MAX | FORBIDDEN |",
        "|--------------------|-----|-----------------|-----|-----------|",
    ]
    for answered in range(question_count, -1, -1):
        low, high, anchor = _score_band(answered, question_count)
        if answered <= 0:
            lines.append(f"| 0 of {question_count} | 0 | 0 | 0 | 1–100 |")
            continue
        if answered == question_count:
            lines.append(f"| {answered} of {question_count} | {low} | {anchor} | 100 | below {low} |")
        else:
            forbidden_parts = []
            if low > 0:
                forbidden_parts.append(f"below {low}")
            if high < 100:
                forbidden_parts.append(f"above {high}")
            forbidden = ", ".join(forbidden_parts) if forbidden_parts else "—"
            lines.append(
                f"| {answered} of {question_count} | **{low}** | **{anchor}** | **{high}** | {forbidden} |"
            )
    lines.append("")
    lines.append(
        "**Discrimination rule:** Scores for different `questions_answered` counts must fall in "
        "**different non-overlapping bands**. Example: 3/5 and 4/5 cannot both receive 65."
    )
    return "\n".join(lines)


def _score_band(answered: int, question_count: int) -> tuple[int, int, int]:
    """Return (low, high, anchor) for questions answered."""
    if answered <= 0:
        return (0, 0, 0)
    if question_count == 5:
        return _FIVE_QUESTION_BANDS.get(answered, (0, 0, 0))
    anchor = min(100, round(answered * 100 / question_count))
    if answered == question_count:
        return (95, 100, 100)
    step = max(100 // question_count, 15)
    low = max(1, anchor - step // 2)
    high = min(anchor + step // 2, 100 - (question_count - answered) * 5)
    return (low, high, anchor)


def _build_scoring_matrix(question_count: int) -> str:
    """Score bands with explicit MIN and MAX — no overlap between counts."""
    lines = [
        "| Substantively answered | Allowed range (MIN–MAX) | Anchor |",
        "|------------------------|-------------------------|--------|",
    ]
    for answered in range(question_count, 0, -1):
        low, high, anchor = _score_band(answered, question_count)
        if low == high:
            band = str(anchor)
        else:
            band = f"{low}–{high}"
        lines.append(f"| {answered} of {question_count} | **{band}** | {anchor} |")
    lines.append(f"| 0 of {question_count} OR module mismatch | **0** | 0 |")
    lines.append("")
    lines.append(
        "**How to pick inside a band:** strong answers → upper third; moderate → near anchor; "
        "weak → lower third. Score **must be ≥ MIN and ≤ MAX** for that row."
    )
    return "\n".join(lines)


def _build_edge_cases() -> str:
    return """### Edge cases (apply before final score):

| Situation | similarity_percentage |
|-----------|----------------------|
| user_answer is empty, blank, whitespace only, or "N/A" | **0** |
| Only template headers / student name filled — no reflection content | **0** |
| Only question numbers or headings copied with no answers | **0** |
| Student explicitly states they learned or understood nothing | **0** |
| Wrong module / unrelated topic (module mismatch) | **0** |
| Gibberish, random text, or completely off-topic content | **0** |
| All {question_count} questions attempted but every answer is factually wrong | **1–15** |
| One question answered weakly (rest blank) | **10–25** |
| Mixed: some strong, some missing — use questions_answered band, adjust for quality |

If multiple edge cases apply, use the **lowest** appropriate score."""


def _build_partial_score_rules(question_count: int) -> str:
    """Fixed percentage rules matching the proven portal prompt style."""
    step = max(100 // max(question_count, 1), 1)
    lines = [
        "**Fixed score by questions answered (use EXACTLY these values):**\n"
    ]
    for answered in range(1, question_count):
        pct = min(100, answered * step)
        q_word = _question_count_word(answered)
        q_label = "Question" if answered == 1 else "Questions"
        lines.append(
            f"**{pct}% Correct Solution Rule**\n"
            f" - If only **{q_word}** reflection {q_label} answered "
            f"(questions_answered = {answered}) OR the reflection covers only about "
            f"{pct}% of **module concepts** → Assign a fixed score of **{pct}**.\n"
        )
    lines.append(
        f"**Reminder:** questions_answered = {question_count} and no mistakes -> **100**. "
        f"questions_answered = 0 or module mismatch -> **0**. "
        f"Do not invent in-between scores like 50, 70, or 90."
    )
    return "\n".join(lines)


def _build_score_lookup(question_count: int) -> str:
    """Exact answered → score lines for the simplified prompt."""
    step = max(100 // max(question_count, 1), 1)
    lines = []
    for answered in range(question_count, -1, -1):
        score = 100 if answered == question_count else min(100, answered * step)
        lines.append(f"* {answered}/{question_count} answered -> **{score}**")
    return "\n".join(lines)


def _count_questions(questions_text: str) -> int:
    items = _extract_question_items(questions_text)
    markers = _count_numbered_question_markers(questions_text)
    # Prefer the larger count so a dropped merge cannot silently reduce total from 5→4
    return max(len(items), markers, 1)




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


def _build_module_context(extracted: dict) -> str:
    """Syllabus/module text the evaluator must align against."""
    blocks: list[str] = []
    for key in ("module_a", "module_b"):
        mod = extracted.get(key) or {}
        name = str(mod.get("module_name") or "").strip()
        number = str(mod.get("module_number") or "").strip()
        raw = str(mod.get("module_raw_text") or "").strip()
        header = " — ".join(p for p in (number, name) if p) or "Module"
        body = raw[:2500] if raw else "(No module text available)"
        blocks.append(f"**{header}**\n{body}")
    return "\n\n".join(blocks) if blocks else "(No module context available)"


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
    questions_numbered = _format_questions_numbered_for_prompt(questions)
    items = _extract_question_items(questions)
    markers = _count_numbered_question_markers(questions)
    question_count = max(len(items), markers, 1)
    question_count_word = _question_count_word(question_count)
    if not items and markers >= 1:
        questions_numbered = _format_questions_list(questions)

    partial_score_rules = _build_partial_score_rules(question_count)

    middle = ASSIGNMENT_PROMPT_MIDDLE.format(
        assessment_title=assessment_title,
        assignment_theme=assignment_theme,
        questions_numbered=questions_numbered,
        question_count=question_count,
        module_context=_build_module_context(extracted),
        mismatch_examples=_mismatch_module_examples(
            assignment_theme,
            extracted.get("other_module_names"),
        ),
        partial_score_rules=partial_score_rules,
    )
    prompt = "\n\n".join(
        [
            ASSIGNMENT_PROMPT_PREFIX.format(subject=subject),
            ASSIGNMENT_PROMPT_REQUIRED_DETAILS,
            middle,
            ASSIGNMENT_PROMPT_OUTPUT_FORMAT,
        ]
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
