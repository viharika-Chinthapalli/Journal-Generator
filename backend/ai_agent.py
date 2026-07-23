from dotenv import load_dotenv
load_dotenv()

import json
import re
import os

from llm_client import complete_chat


# ================================================================
# PLACEHOLDER VALIDATOR
# Call this on every prompt BEFORE sending to the LLM.
#
# How the template escaping works:
#   {subject}          → single brace = Python fills this via .format()
#   {{project_text}}   → double brace = becomes {project_text} AFTER .format()
#                        This is intentional — the model sees it as a
#                        runtime placeholder that the student/app fills later.
#
# After .format() runs, any remaining {word} tokens that are NOT in the
# intentional_runtime set mean a .format() key was missing → crash early.
# ================================================================
INTENTIONAL_RUNTIME_PLACEHOLDERS = {
    # These appear literally in the final prompt for the model to read.
    # They are NOT Python format keys — they are filled at evaluation time.
    "project_text",
    "actual_answer",
    "user_answer",
    # These appear in the JSON output block at the bottom of the prompt.
    "similarity_percentage",
    "appreciation_feedback",
    "improvement_feedback",
    "_",
}

def _validate_prompt(prompt: str, label: str) -> None:
    """
    Scans the built prompt for any leftover {placeholder} that should have
    been filled by .format() but wasn't.

    Raises ValueError with the exact missing key names so you can fix fast.
    """
    remaining = re.findall(r'\{([^{}\n]+)\}', prompt)
    missed = [p.strip() for p in remaining if p.strip() not in INTENTIONAL_RUNTIME_PLACEHOLDERS]
    if missed:
        raise ValueError(
            f"\n[PLACEHOLDER ERROR in {label}]\n"
            f"The following placeholders were NOT filled before the LLM call:\n"
            f"  {missed}\n"
            f"Fix: make sure all these keys are passed to .format() in generate_journal_content()\n"
        )


# ================================================================
# RJ PROMPT TEMPLATE
#
# Single-brace {key}     → filled by Python .format()
# Double-brace {{key}}   → becomes {key} in final string (intentional)
# ================================================================
RJ_PROMPT_TEMPLATE = """You are an experienced course instructor evaluating a student's reflective response for a specific module in the course. Each module explores distinct concepts, and you must assess whether the student's reflection shows genuine understanding, emotional engagement, learning insight, and practical application ability — based on the intended meaning, not just matching words.

Required Details:
Project_text: {{project_text}}
actual answer: {{actual_answer}}
User answer: {{user_answer}}

Evaluation Context:
The current evaluation is for the subject {subject} – {module_number}: {module_name}.
This module covers the following key topics and concepts:
{topics_inline}

You must use this module context to interpret what the student was reflecting on. Their reflection should meaningfully relate to these {module_name_lower}-related concepts.

Evaluation Purpose:
Your goal is to evaluate how semantically similar the student's reflection (user_answer) is to the ideal reflection (actual_answer) for the given module (project_text). Both answers might use different phrasing, vocabulary, or sentence structure — but you must compare the depth of meaning, intent, and understanding.
In addition to analyzing the project_text, actual_answer, and user_answer, you must also reference the Module Context section to ensure the student's reflection meaningfully aligns with the topics, learning objectives, and key concepts defined for this module.
Assign a similarity score (1–100) that reflects how well the student's answer aligns conceptually with both the expected reflection and the specified module context, even if the wording differs.

IMPORTANT GUARANTEE RULE:
If the student's reflection fully covers the correct topics of {module_number} ({topics_guarantee}), includes all four reflection areas (Experience, Feelings, Learning, Application), and contains NO conceptual mistakes, then you MUST assign 100 without any deductions.


ADDITIONAL OVERRIDE RULES:

* Do NOT penalize the presence of a "Conclusion" section.
* If the student's meaning is accurate and clearly aligned with {module_number}, phrasing differences must NOT lower the score.
* If the student's reflection is complete, structured, and accurate, similarity score must be 100.
* Only assign less than 100 if the reflection contains real mistakes, irrelevant content, or incorrect module alignment.

Important Module Alignment Rule:
Before assigning the score, check if the user_answer reflects content from a different module (e.g., {mismatch_examples}). If the reflection primarily discusses unrelated topics not included in {module_number}, it should be considered a module mismatch. In such cases:

Assign a score of 0, even if the reflection is well written.
Clearly state in the feedback that the reflection does not match the intended {module_number} content.
Encourage the student to focus on the correct module concepts ({module_concepts_encourage}) in future reflections.

Reflection Evaluation Dimensions:
Evaluate the student's answer using the four key reflection areas, checking for meaning and conceptual completeness:

{reflection_dimensions}

Scoring and Logic:
Module Mismatch Rule
If the reflection discusses another module → score = 0
100% Guarantee Rule
If all {module_number} topics + all 4 reflection areas + no mistakes → score = 100
20% Correct Solution Rule
If the reflection contains only around 20% of module concepts OR only one reflection section OR very short/vague → Assign a fixed score of 20.Do NOT use similarity range scoring.
50% Correct Solution Rule
If the reflection contains about 50% of module content AND at least two reflection sections with moderate detail → Assign a fixed score of 50.This overrides similarity scoring.
Similarity Scoring Ranges (Only If Above Rules Don't Apply)
0–15: Irrelevant, off-topic, or missing required format
16–35: Mentions only a few {module_name_lower}-related concepts but the reflection lacks clarity, depth, emotional insight, or meaningful application.
36–55: Partial reflection; minimal insight or vague emotional/application points
56–75: Good reflection; covers most areas but lacks detail
76–90: Strong reflection; meaningful understanding, emotion, and application
91–100: Excellent semantic match — clear, structured, deep, emotionally aware, and practical

Rule for Top Scores (Fix for 95 Cap):
If the reflection demonstrates strong conceptual understanding of {module_name_lower} — even without mentioning every technical term — award full 100.

Incorrect Understanding Rule:
If the student clearly misunderstands {module_name_lower} concepts (e.g., {incorrect_understanding_example}), assign 0.

Additional Rules:
– If the student's structure doesn't follow 4 areas → deduct 10–20  
– If vague/generic → cap at 40  
– If any section missing → deduct 10–15  
– If meaning equivalent but phrasing different → still 90–100  
– If copied verbatim → reduce 5–10  
– If reflection belongs to another module → score 0  

Feedback Guidelines:
appreciation_feedback:
{appreciation_hint}

improvement_feedback:
{improvement_hint}

Please provide your response in this valid JSON format:
{{{{
"similarity_percentage": _,
"appreciation_feedback": _,
"improvement_feedback": _
}}}}
Do not include any other fields in the valid RFC8259 compliant JSON. Don't add Notes at the end, only respond with valid JSON."""


# ================================================================
# RLJ PROMPT TEMPLATE
# ================================================================
RLJ_PROMPT_TEMPLATE = """You are an experienced course instructor evaluating a student's reflective lab journal for the **{subject}** course.
Your task is to assess whether the student's reflection demonstrates conceptual understanding, emotional engagement, analytical explanation, practical experimentation, and concluding insight — based on meaning, not word matching.

Required Details:

Project_text: {{project_text}}
actual answer: {{actual_answer}}
User answer: {{user_answer}}

---

Evaluation Context:
This evaluation is for the Reflective Lab Journal (20 Marks Total) of the **{subject}** course.
The reflection is divided into five sections, each with its own purpose and weightage:

---

### **Module Mismatch Rule (Universal Strict Rule)**

Before scoring, first verify whether the `user_answer` is clearly related to the **current module context** given in this prompt, which is **{module_number}: {module_name} ({lab_title})**.

If the reflection does **NOT** meaningfully discuss the key {module_number} topics such as:

{topics_bullets}

Then it must be treated as a **module mismatch**, even if the writing is high quality.

### **Module Mismatch Scoring Rule**

If a module mismatch is detected:

* Assign **total_score = 0 / 20**
* Assign **similarity_percentage = 0**
  Even if the reflection is well written, structured, detailed, emotional, or logically explained.

This rule overrides all other rubric scoring.

---

## **Journal Sections (STRICT TEMPLATE MATCH – DOCX ALIGNED)**

The student submission is written under **exactly these five headings** (as per university format):

1. **Concrete Experience**
2. **Reflective Observation**
3. **Abstract Conceptualization**
4. **Active Experimentation**
5. **Conclusion**

Rules:

* Evaluate content **only within its section**
* Do **NOT** expect sub-questions
* Do **NOT** reward formatting, structure, or effort
* If a section is missing or blank → **that section = 0 marks**

---

### **1. Concrete Experience – 4 Marks (20%)**

Focus: Key concepts learned + lab tasks completed.

Look for answers related to:

* What key concepts did you learn?
* What tasks did you complete in the lab?

Look for mentions of **{module_number} concepts** such as {keywords_inline}.

---

### **2. Reflective Observation – 4 Marks (20%)**

Focus: Emotional reaction and challenges faced while learning.

Look for answers related to:

* How did you feel while learning these concepts?
* What challenges did you face in the lab?

Evaluate authenticity of feelings (confusion, excitement, difficulty) and technical context of challenges related to {module_name}.

---

### **3. Abstract Conceptualization – 7 Marks (35%)**

Focus: Explanation of topics covered in class with depth and organization.

Look for answers related to:

* Explain all the topics covered in the class in detail?

Check for coverage of ≥ 4 distinct topics such as:

{topics_bullets}

This is the core conceptual section with the highest weightage.

---

### **4. Active Experimentation – 4 Marks (20%)**

Focus: Documentation of lab experiments or hands-on tasks.

Look for answers related to:

* Explain in detail about Lab Experiments?

Evaluate clarity of what was built, concepts applied related to **{module_name}**, and outcomes achieved.

---

### **5. Conclusion – 1 Mark (5%)**

Focus: Key takeaways or learning insights from the module.

Look for answers related to:

* What are your key takeaways from this module?

Assess for specific or meaningful learning points related to {module_name}.

---

## **Scoring System**

Total Marks = 20 (max).

Section 1 – Concrete Experience (4 marks)
4 = ≥ 4 concepts + ≥ 2 lab tasks clearly described.
3 = 3 concepts + 1–2 tasks.
2 = 2 concepts briefly described.
1 = 1 concept or vague tasks.
0 = off-topic or no concepts.

Section 2 – Reflective Observation (4 marks)
4 = Authentic emotions + ≥ 2 challenges with context.
3 = Real feelings + 1–2 challenges.
2 = Basic feelings + generic challenges.
1 = Minimal reflection.
0 = No reflection or challenges.

Section 3 – Abstract Conceptualization (7 marks)
6–7 = ≥ 4 topics explained in depth with examples.
4–5 = 3 topics well explained.
2–3 = 2 topics with basic explanation.
1 = 1 topic only.
0 = off-topic or no explanation.

Section 4 – Active Experimentation (4 marks)
4 = ≥ 2 experiments detailed with approach + outcome.
3 = Clear experiment descriptions with technical detail.
2 = Basic experiment mention.
1 = Vague description.
0 = No experiment documented.

Section 5 – Conclusion (1 mark)
1 = 2–3 specific takeaways or 1 strong insight.
0.5 = Any brief reflection.
0 = Blank or irrelevant.

---

## **Scoring and Logic**

Compute `total_score / 20` then convert to `similarity_percentage (= total_score × 5)`.

Accept semantic equivalence over exact word matching.
Penalize off-topic reflections (0 score for that section).
Ensure balance between conceptual and emotional reflection.

---

## **Feedback Guidelines**

appreciation_feedback:
Acknowledge clarity, honesty, coverage of **{module_name}** concepts, and connection to real lab experience.

improvement_feedback:
Suggest specific ways to enhance weaker sections related to {module_name} and {lab_title}.

---

## **Final Output Format (STRICT JSON ONLY)**

Return ONLY valid RFC8259 compliant JSON:

{{
"similarity_percentage": _,
"appreciation_feedback": _,
"improvement_feedback": _
}}
Do not include any other fields.
Don't add Notes at the end, only respond with valid json."""


# ================================================================
# RJ CONTENT TEMPLATE
# ================================================================
RJ_CONTENT_TEMPLATE = """\nWhat I Understood from {module_number} (2000 Words)\n<br>\n\n**Topics Covered**:\n{topics_covered}

**Journal Entry Guidelines**:\n\n1. **Experience (Class Content)**\n\n → Briefly describe the topics or concepts discussed during the class.\n\n2. **Feelings (Emotional Reactions)**\n\n → Share your emotional reactions and thoughts during the class.\n → How did you feel while learning this theory?\n → Did the class evoke specific emotions or questions?\n\n3. **Learning (Key Insights)**\n\n → Reflect on what you learned from the class.\n → Highlight the key insights or fundamental concepts you gained from the class.\n\n4. **Application (Practical Use)**\n\n → Describe how you plan to apply the theory you've learned in real-life situations or in your academic/career endeavors.\n → Explain the practical utility of this theory.\n\n> **Submission format:**\n> **[Download Submission Format (.docx)]({submission_template_url})**\n\n> **Sample Solution Format**\n> [Sample Solution]({sample_solution_url})\n\n#### **Instructions**\n\n* **Do not remove or alter the college logo, header, or table format** in the document.\n* **Enter only your personal details** (Name, Registration Number, Class, Section, Term, Year, Subject Name, and Assessment Name) in the table provided.\n* **Do not modify the template structure or alignment.**\n* Write your responses **only under the respective section headings:**\n\n * Experience (Class Reflection)\n * Feelings (Emotional Reactions)\n * Learning (Key Insights)\n * Application (Practical Use)\n* Once you have completed the document, convert it to PDF format (.pdf) before submission.\n* **Save the file** with the naming format:\n `StudentName_RegistrationNumber_ReflectiveJournal.pdf`\n* Submit only the PDF file.\n"""


# ================================================================
# RLJ CONTENT TEMPLATE
# ================================================================
RLJ_CONTENT_TEMPLATE = """What I Understood from {module_number} (2000 Words) \n<br>\n**Topics Covered**:\n{topics_covered}

**Journal Entry Guidelines**:\n\n1. **Concrete Experience (4 Marks)**\n\n → What key concepts did you learn?\n → What tasks did you complete in the lab?\n\n2. **Reflective Observation (4 Marks)**\n\n → How did you feel while learning these concepts?\n → What challenges did you face in the lab?\n\n3. **Abstract Conceptualization (7 Marks)**\n\n → Explain all the topics covered in the class in detail\n\n4. **Active Experimentation (4 Marks)**\n\n → Explain in detail about Lab Experiments\n\n5. **Conclusion (1 Mark)**\n\n → What are your key takeaways from this module?\n\n> **Submission format:**\n> **[Download Submission Format (.docx)]({submission_template_url})**\n\n> **Sample Solution Format**\n> [Sample Solution]({sample_solution_url})\n\n#### **Instructions**\n\n* **Do not remove or alter the college logo, header, or table format** in the document.\n\n* **Enter only your personal details** (Name, Registration Number, Class, Section, Term, Year, Subject Name, and Assessment Name) in the table provided.\n\n* **Do not modify the template structure or alignment.**\n\n* Write your responses **only under the respective section headings:**\n\n * Concrete Experience (4 Marks)\n * Reflective Observation (4 Marks)\n * Abstract Conceptualization (7 Marks)\n * Active Experimentation (4 Marks)\n * Conclusion (1 Mark)\n\n* Once you have completed the document, convert it to PDF format (.pdf) before submission.\n\n* **Save the file** with the naming format:\n `StudentName_RegistrationNumber_ReflectiveLabJournal.pdf`\n* Submit only the PDF file."""


# ================================================================
# LLM CALLER — OpenAI-compatible chat API (same interface as old Groq)
# ================================================================
def _call_groq(prompt: str, max_tokens: int = 2000) -> str:
    return complete_chat(prompt, max_tokens=max_tokens)


# ================================================================
# CALL 1 — Extract module data from syllabus text
# ================================================================
def extract_module_data(syllabus_text: str, week: int) -> dict:
    prompt = f"""You are an expert academic syllabus reader tasked with extracting individual teachable concepts from a university syllabus.

STEP 1 — Find the correct module:
Week number maps to module: Week 1=Module-I, Week 2=Module-II, ... Week 10=Module-X.
Locate that module in the syllabus and read its full content.

STEP 2 — Extract every individual concept:
Syllabi are written inconsistently. The same information may be written in many styles.
Your job is to read past the punctuation and extract each individual concept a student would learn.

Here are ALL the patterns you may encounter — handle every one of them:

  PATTERN 1 — Colon separates topic name from its sub-topics:
    "Multi-Dimensional Lists: Creating 2-D List, Matrix Operations - addition, multiplication, transpose"
    → ["Multi-Dimensional Lists", "Creating 2-D List", "Matrix Addition", "Matrix Multiplication", "Matrix Transpose"]

  PATTERN 2 — Dash separates a group name from comma-listed items:
    "Attributes - class attributes, Instance attributes, Access Modifiers"
    → ["Class Attributes", "Instance Attributes", "Access Modifiers"]

  PATTERN 3 — Plain comma list with no heading:
    "Procedural vs OOP, OOP Concepts, classes and objects"
    → ["Procedural vs Object-Oriented Approach", "OOP Concepts", "Classes and Objects"]

  PATTERN 4 — Mixed: group heading + dash + comma items:
    "Methods - Instance, class, and static methods"
    → ["Instance Methods", "Class Methods", "Static Methods"]

  PATTERN 5 — Parentheses around sub-topics:
    "Sorting Algorithms (Bubble Sort, Selection Sort, Insertion Sort)"
    → ["Bubble Sort", "Selection Sort", "Insertion Sort"]

  PATTERN 6 — Slash-separated variants:
    "Read/Write/Append file operations"
    → ["Reading Files", "Writing Files", "Appending to Files"]

  PATTERN 7 — Ampersand or 'and' joining two concepts:
    "Stack & Queue using arrays"
    → ["Stack", "Queue"]

  PATTERN 8 — Semicolons as separators:
    "HTML forms; form validation; input types"
    → ["HTML Forms", "Form Validation", "Input Types"]

  PATTERN 9 — 'vs' comparing two approaches:
    "Procedural vs Object-Oriented approach"
    → ["Procedural Programming", "Object-Oriented Programming"]

  PATTERN 10 — Numbered or lettered sub-items:
    "1. Variables 2. Data Types 3. Operators"
    → ["Variables", "Data Types", "Operators"]

  PATTERN 11 — Nested colon + comma inside parentheses:
    "Functions: Declaration, Expression; Arrow Functions, Callbacks"
    → ["Function Declaration", "Function Expression", "Arrow Functions", "Callback Functions"]

  PATTERN 12 — Single standalone concept with no separator:
    "Implementing Encapsulation"
    → ["Implementing Encapsulation"]

  PATTERN 13 — 'more' or 'etc' at end of list (ignore these words):
    "push(), pop(), splice(), and more methods"
    → ["push() Method", "pop() Method", "splice() Method"]

  PATTERN 14 — Hyphenated compound concepts (keep together):
    "Short-hand expressions, list creation with conditions and filtering"
    → ["Short-hand Expressions", "List Creation with Conditions", "List Filtering"]

UNIVERSAL RULES — apply regardless of pattern:
- Every entry in "topics" must be ONE individual concept only
- Title Case every entry: "class attributes" → "Class Attributes"
- 2 to 6 words per topic maximum
- NEVER include raw syllabus text with commas, colons, or dashes inside a single topic entry
- NEVER merge two separate concepts into one entry
- NEVER invent concepts not present in the syllabus
- If a concept genuinely stands alone (Pattern 12), keep it as-is
- For scope_keywords: pick 8-14 exact technical terms a student would write in their journal

Return ONLY a valid JSON object (no extra text, no markdown, no code fences):
{{
  "subject_name": "full subject/course name from the syllabus header",
  "module_number": "Module-I through Module-X matching week {week}",
  "module_name": "the module title exactly as written in the syllabus",
  "module_raw_text": "copy the EXACT lines of this module from the syllabus — word for word, unchanged, including all sub-topics",
  "topics": [
    "One individual concept per entry",
    "Title Case",
    "2 to 6 words maximum",
    "No commas or colons inside any single entry"
  ],
  "lab_title": "title of the Week {week} lab experiment from the Laboratory section",
  "lab_description": "one sentence describing what the student builds in the lab",
  "scope_keywords": [
    "8 to 14 exact technical terms from this module"
  ]
}}

SYLLABUS:
{syllabus_text}
"""
    raw = _call_groq(prompt, max_tokens=6000)
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw.strip())


def extract_course_subject(syllabus_text: str) -> str:
    """Top-level course name from syllabus header (not a single module title)."""
    prompt = f"""Read this university syllabus and return ONLY the full course/subject name from the document title or header.

Examples of correct output:
- Indian History and Culture
- Environmental Science
- Object Oriented Programming with Java

Do NOT return a module name like "Understanding Culture and Heritage".
Return only the course name, no quotes or punctuation.

SYLLABUS EXCERPT:
{syllabus_text[:5000]}
"""
    raw = _call_groq(prompt, max_tokens=40).strip().strip('"').strip("'")
    return raw if raw and len(raw) < 120 else ""


def list_syllabus_module_names(syllabus_text: str) -> list[str]:
    """All module titles from a syllabus — used for mismatch hints in prompts."""
    prompt = f"""List every module title from this syllabus.

Return ONLY a JSON array of strings, e.g. ["Module One Title", "Module Two Title"].
Use exact module titles as written. Include all modules you can find.

SYLLABUS:
{syllabus_text[:12000]}
"""
    raw = _call_groq(prompt, max_tokens=500)
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```$", "", raw)
    data = json.loads(raw)
    if isinstance(data, list):
        return [str(x).strip() for x in data if str(x).strip()]
    return []


def _format_topics_comma(topics: list[str]) -> str:
    """Comma-separated topic list for prompt prose."""
    items = [str(t).strip().rstrip(".") for t in topics if str(t).strip()]
    if not items:
        return "the key topics for this module"
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + ", and " + items[-1]


def _format_topics_lowercase_comma(topics: list[str]) -> str:
    return _format_topics_comma([t.lower() for t in topics])


def _build_rj_reflection_dimensions(
    module_name: str,
    topics: list[str],
    scope_keywords: list[str],
) -> str:
    topics_lower = _format_topics_lowercase_comma(topics)
    kw_sample = ", ".join(k.lower() for k in scope_keywords[:4]) if scope_keywords else topics_lower
    module_l = module_name.strip().lower()

    return f"""Experience (Class Content)
– Does the answer mention the topics covered ({topics_lower})?
– Does it reflect correct awareness of what was taught?

Feelings (Emotional Reactions)
– Does the student express how they felt while learning {module_l} (confident, interested, challenged, curious)?
– Does their emotional reaction connect with the learning process?

Learning (Key Insights)
– Does the student explain what they learned conceptually (e.g., {kw_sample})?
– Do they mention deeper insights like why these concepts are useful for understanding {module_l}?

Application (Practical Use)
– Does the student explain how they plan to apply {module_l} concepts in real programs or situations?
– Is the application realistic and clearly tied to the module topics?"""


def _build_rj_module_concepts_encourage(
    topics: list[str],
    scope_keywords: list[str],
) -> str:
    picked: list[str] = []
    for item in topics + scope_keywords:
        label = str(item).strip().lower()
        if label and label not in picked:
            picked.append(label)
        if len(picked) >= 6:
            break
    return ", ".join(picked) if picked else "the correct module concepts"


def _build_rj_mismatch_examples(
    subject: str,
    module_number: str,
    module_name: str,
    topics: list[str],
    syllabus_text: str | None = None,
) -> str:
    if syllabus_text:
        names = list_syllabus_module_names(syllabus_text)
        module_l = module_name.lower()
        others = [
            n.strip()
            for n in names
            if n.strip()
            and module_l not in n.lower()
            and n.lower() not in module_l
        ]
        if others:
            return ", ".join(others[:7])

    topics_inline = _format_topics_comma(topics)
    prompt = f"""Course: {subject}
Current module: {module_number}: {module_name}
Topics: {topics_inline}

List 5-7 concepts or topics from OTHER modules in this same course (NOT this module) that would indicate the student wrote about the wrong module.
Return ONLY a lowercase comma-separated list, no quotes, no explanation."""
    raw = _call_groq(prompt, max_tokens=100).strip().strip('"').strip("'")
    return raw if raw and len(raw) < 250 else "topics from other modules in this course"


def _build_rj_incorrect_understanding_example(
    module_name: str,
    topics: list[str],
) -> str:
    if topics:
        first = str(topics[0]).strip().lower()
        second = str(topics[1]).strip().lower() if len(topics) > 1 else "related concepts"
        return f"confusing {first} with {second} or mixing them with unrelated module topics"
    return f"misunderstanding core {module_name.strip().lower()} concepts"


def _build_rj_feedback_hints(
    module_number: str,
    module_name: str,
    topics: list[str],
) -> tuple[str, str]:
    topics_lower = _format_topics_lowercase_comma(topics[:3])
    appreciation = (
        f"Highlight strong points like clear understanding of {topics_lower}, "
        f"meaningful emotional reflection, or practical examples tied to {module_name.lower()}."
    )
    improvement = (
        f"Give one specific suggestion tied to {module_number}, such as demonstrating "
        f"a practical example or describing how {module_name.lower()} concepts apply in real use."
    )
    return appreciation, improvement


# ================================================================
# HELPER — Build properly formatted topics_covered for RJ
#
# The syllabus topics array can come in many shapes:
#   "JS Classes: Class, Inheritance"           ← has colon separator
#   "Attributes - class attributes, Instance attributes, Access Modifiers"  ← NO colon, comma list
#   "Implementing Encapsulation"               ← single concept, no separator
#
# This function asks Groq to break these down into individual concept
# headings with a DIFFERENT one-line description for each — never repeating
# the concept name as its own description.
# ================================================================
def _build_rj_topics_covered(
    module_number: str,
    module_name: str,
    module_raw_text: str,
    scope_keywords: list,
) -> str:
    """
    Reads the RAW module text directly from the syllabus and asks the AI
    to identify every individual concept taught — no pattern matching,
    no separator guessing, no intermediate topics array needed.

    Input:  the exact text as it appears in the syllabus for this module
    Output: one → **Concept**: description line per concept
    """
    keywords_list = ", ".join(scope_keywords)

    prompt = f"""You are formatting the "Topics Covered" section for a Reflective Journal.

Below is the EXACT text from the syllabus for {module_number}: {module_name}.

SYLLABUS MODULE TEXT:
{module_raw_text}

Generate ONE line per individual concept in EXACTLY this format:
→ **[Concept Name]**: [short phrase — 3 to 5 words only]

STRICT RULES:
- Read the module text and identify every individual teachable concept
- Concept Name: Title Case, 2–4 words maximum
- Description: 3 to 5 words ONLY — a brief label, NOT a full sentence
- Never mention the app, project, or lab in the description
- Never repeat the concept name in the description
- Do NOT over-explain — keep it minimal and direct
- Do NOT add concepts not in the module text
- Do NOT use bullets, numbers, or any formatting except the → **name**: description pattern
- Return ONLY the formatted lines, nothing else

"""

    raw = _call_groq(prompt, max_tokens=600)
    raw = re.sub(r"^```[^\n]*\n", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"\n?```$", "", raw.strip())
    return raw.strip() + "\n"


# ================================================================
# HELPER — Build rich nested topics_covered for RLJ
#
# Produces format like:
#   → **Movie Library App**: Building an OOP-based app structure
#       → **Classes**: Using class syntax to model data
#       → **Inheritance**: Extending classes for reusability
#       → **Promises**: Using promises for async operations
#       → **Async/Await**: Consuming promises with async/await for data fetching
#
# The top line is the lab experiment name.
# Each sub-line is one syllabus topic mapped to what the student
# actually DOES with it inside that specific app.
# ================================================================
def _build_rlj_topics_covered(
    module_number: str,
    module_name: str,
    lab_title: str,
    lab_description: str,
    module_raw_text: str,
    scope_keywords: list,
) -> str:

    keywords_list = ", ".join(scope_keywords)

    prompt = f"""You are building the "Topics Covered" section for a Reflective Lab Journal content card.

Lab Experiment: {lab_title}
Module: {module_number} — {module_name}

SYLLABUS MODULE TEXT:
{module_raw_text}

Generate the Topics Covered block in EXACTLY this format:

→ **[App Name]**: [4 to 6 words describing the app purpose]
    → **[Concept 1]**: [3 to 5 words only]
    → **[Concept 2]**: [3 to 5 words only]
    [one line per concept from the module text]

STRICT RULES:
- First line: lab app name + very short purpose (4–6 words)
- Sub-lines: one per concept, description is 3–5 words ONLY
- Concept names: Title Case, 2–4 words
- Keep descriptions minimal — a label, not a sentence
- Do NOT mention the app name again in sub-line descriptions
- Do NOT over-explain or add context not in the module text
- Do NOT add concepts not present in the module text
- Return ONLY the formatted block, nothing else

"""

    raw = _call_groq(prompt, max_tokens=600)
    # Strip any stray markdown fences the model might add
    raw = re.sub(r"^```[^\n]*\n", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"\n?```$", "", raw.strip())
    return raw.strip()

# ================================================================
# CALL 2 — Build prompts + generate model answer
# ================================================================
def generate_journal_content(
    extracted: dict,
    journal_type: str,
    template_doc_url: str | None = None,
    sample_solution_url: str | None = None,
    syllabus_text: str | None = None,
) -> dict:

    # ── Pull all fields from extracted dict ─────────────────────────────────
    subject         = extracted["subject_name"]
    module_number   = extracted["module_number"]
    module_name     = extracted["module_name"]
    topics          = extracted["topics"]
    lab_title       = extracted["lab_title"]
    lab_description  = extracted["lab_description"]
    scope_keywords   = extracted["scope_keywords"]
    module_raw_text  = extracted.get("module_raw_text", "\n".join(topics))  # fallback to topics if missing

    # ── Pre-build all string variants needed in templates ───────────────────
    topics_str       = "\n".join(f"- {t}" for t in topics)
    keywords_str     = ", ".join(scope_keywords)
    topics_bullets   = "\n".join(f"* {t}" for t in topics)
    keywords_bullets = "\n".join(f"* {k}" for k in scope_keywords)
    keywords_inline  = ", ".join(scope_keywords[:5])

    # ── RJ topics_covered: AI-formatted — each concept gets a proper one-line
    #    description. Fixes the repeat bug where topic names with no colon
    #    separator were copy-pasted as both heading and description.
    #
    #    → **Class Attributes**: Class-level variables shared across all instances
    #    → **Instance Attributes**: Object-specific variables defined in __init__
    #    → **Access Modifiers**: public, _protected, __private naming conventions
    #    → **Encapsulation**: Bundling data and methods, restricting direct access
    rj_topics_covered_md = _build_rj_topics_covered(
        module_number=module_number,
        module_name=module_name,
        module_raw_text=module_raw_text,
        scope_keywords=scope_keywords,
    )

    # ── RLJ topics_covered: rich nested format anchored to lab experiment ────
    #    Top line = the app being built (from lab_title / lab_description)
    #    Sub-lines = each concept mapped to what the student does in that app
    #    This is generated by a dedicated Groq call so it's always accurate.
    rlj_topics_covered_md = _build_rlj_topics_covered(
        module_number=module_number,
        module_name=module_name,
        lab_title=lab_title,
        lab_description=lab_description,
        module_raw_text=module_raw_text,
        scope_keywords=scope_keywords,
    )

    # ── Build content strings ────────────────────────────────────────────────
    rj_submission_url = template_doc_url or (
        "https://nxtwave-website-media-files.s3.ap-south-1.amazonaws.com/"
        "placement-happenings/Reflective+Journal+Format.docx"
    )
    rlj_submission_url = template_doc_url or (
        "https://nxtwave-website-media-files.s3.ap-south-1.amazonaws.com/"
        "placement-happenings/ReflectiveLabJournalFormat.docx"
    )
    rj_sample_url = sample_solution_url or (
        "https://docs.google.com/document/d/1r5L3yTBdaMfKjiJwWvSp9UP7UoyBmzVVvQ-8mTWYu2s/edit?usp=sharing"
    )
    rlj_sample_url = sample_solution_url or (
        "https://nkb-backend-ccbp-media-static.s3-ap-south-1.amazonaws.com/"
        "ccbp_beta/media/content_loading/uploads/"
        "81ccdc66-a2d0-4ec5-873e-042e7ec3387b_Sample%20Solution%20Format.docx"
    )

    rj_content = RJ_CONTENT_TEMPLATE.format(
        module_number=module_number,
        topics_covered=rj_topics_covered_md,
        submission_template_url=rj_submission_url,
        sample_solution_url=rj_sample_url,
    )
    rlj_content = RLJ_CONTENT_TEMPLATE.format(
        module_number=module_number,
        topics_covered=rlj_topics_covered_md,
        submission_template_url=rlj_submission_url,
        sample_solution_url=rlj_sample_url,
    )

    # ── Build RJ prompt ──────────────────────────────────────────────────────
    topics_inline = _format_topics_comma(topics)
    topics_guarantee = _format_topics_lowercase_comma(topics)
    reflection_dimensions = _build_rj_reflection_dimensions(
        module_name, topics, scope_keywords
    )
    mismatch_examples = _build_rj_mismatch_examples(
        subject, module_number, module_name, topics, syllabus_text
    )
    module_concepts_encourage = _build_rj_module_concepts_encourage(
        topics, scope_keywords
    )
    incorrect_understanding_example = _build_rj_incorrect_understanding_example(
        module_name, topics
    )
    appreciation_hint, improvement_hint = _build_rj_feedback_hints(
        module_number, module_name, topics
    )

    rj_prompt = RJ_PROMPT_TEMPLATE.format(
        subject=subject,
        module_number=module_number,
        module_name=module_name,
        module_name_lower=module_name.strip().lower(),
        topics_inline=topics_inline,
        topics_guarantee=topics_guarantee,
        mismatch_examples=mismatch_examples,
        module_concepts_encourage=module_concepts_encourage,
        reflection_dimensions=reflection_dimensions,
        incorrect_understanding_example=incorrect_understanding_example,
        appreciation_hint=appreciation_hint,
        improvement_hint=improvement_hint,
    )

    # ── VALIDATE — crash before Groq call if anything is missing ────────────
    _validate_prompt(rj_prompt, "RJ_PROMPT")

    # ── Build RLJ prompt ─────────────────────────────────────────────────────
    rlj_prompt = RLJ_PROMPT_TEMPLATE.format(
        subject=subject,
        module_number=module_number,
        module_name=module_name,
        lab_title=lab_title,
        topics_bullets=topics_bullets,
        keywords_bullets=keywords_bullets,
        keywords_inline=keywords_inline
    )

    # ── VALIDATE — crash before Groq call if anything is missing ────────────
    _validate_prompt(rlj_prompt, "RLJ_PROMPT")

    # ── Generate model answer ────────────────────────────────────────────────
    if journal_type == "RJ":
        answer_prompt = f"""Write a model Reflective Journal answer for a student in the {subject} course.

Module: {module_number}: {module_name}
Topics covered:
{topics_str}

Follow EXACTLY this 5-section structure (600-800 words):

1. Experience (Class Content):
Describe all topics taught, instructor explanations, examples used.
Be specific to: {topics_str}

2. Feelings (Emotional Reactions):
Share emotions: initial confusion, excitement, specific challenges, growing confidence.
Mention challenges specific to {module_name}.

3. Learning (Key Insights):
Explain each topic in detail. Key concepts, how things connect.
Cover all topics: {topics_str}

4. Application (Practical Use):
Describe 2+ real-world applications. How to use in projects/career.

Conclusion:
1-2 sentences. Key takeaway from {module_name}.

Rules:
- First-person student reflection
- Naturally mention at least 5 of: {keywords_str}
- Only {module_name} topics
- 3-5 sentences per section minimum
"""
    else:
        answer_prompt = f"""Write a model Reflective Lab Journal answer for a student in the {subject} course.

Module: {module_number}: {module_name}
Lab: {lab_title}
Lab description: {lab_description}
Topics: {topics_str}

Follow EXACTLY this 5-section Kolb structure (800-1000 words):

1. Concrete Experience
What key concepts did you learn?
[Topics learned, all from: {topics_str}]
What tasks did you complete in the lab?
[Specific tasks from: {lab_title}]

2. Reflective Observation
How did you feel while learning these concepts?
[Emotions specific to {module_name}]
What challenges did you face in the lab?
[Technical challenges from {lab_title}]

3. Abstract Conceptualization
Explain all the topics covered in the class in detail?
[Sub-heading for EACH topic in: {topics_str}]

4. Active Experimentation
Explain in detail about Lab Experiments?
[Step-by-step: {lab_title}, what was built, tested, outcomes]

5. Conclusion
What are your key takeaways from this module?
[2-3 specific takeaways from {module_name}]

Rules:
- First-person student reflection
- Naturally mention at least 5 of: {keywords_str}
- Sub-headings in section 3 for each topic
"""

    model_answer = _call_groq(answer_prompt, max_tokens=3000)

    return {
        "rj_topics_covered":  rj_topics_covered_md,   # flat  → used by excel_builder for RJ sheet
        "rlj_topics_covered": rlj_topics_covered_md,  # rich  → used by excel_builder for RLJ sheet
        "model_answer":       model_answer,
        "rj_prompt":          rj_prompt,
        "rlj_prompt":         rlj_prompt,
        "rj_content":         rj_content,
        "rlj_content":        rlj_content,
    }