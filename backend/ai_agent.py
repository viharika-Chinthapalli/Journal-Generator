from dotenv import load_dotenv
load_dotenv()

from groq import Groq
import json
import re
import os

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"


# ================================================================
# PLACEHOLDER VALIDATOR
# Call this on every prompt BEFORE sending to Groq.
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
            f"The following placeholders were NOT filled before the Groq call:\n"
            f"  {missed}\n"
            f"Fix: make sure all these keys are passed to .format() in generate_journal_content()\n"
        )


# ================================================================
# RJ PROMPT TEMPLATE
#
# Single-brace {key}     → filled by Python .format()
# Double-brace {{key}}   → becomes {key} in final string (intentional)
# ================================================================
RJ_PROMPT_TEMPLATE = """You are an experienced course instructor evaluating a student's **Reflective Journal** submission for the **{subject}** course.

Your role in this task is **NOT holistic grading**, but **STRICT NUMERICAL EVALUATION**.

You must assess whether the student's reflection demonstrates **conceptual understanding, emotional engagement, analytical explanation, practical experimentation, and concluding insight** — **based strictly on what is explicitly written**, **NOT inferred intent**, **NOT word matching**, and **NOT answer length**.

---

## **Required Details**

Project_text: {{project_text}}
actual answer: {{actual_answer}}
User answer: {{user_answer}}

---

## **Student Answer Format (MANDATORY REFERENCE)**

The student submission follows the official university reflective journal template and is written under **exactly these five headings**:

1. **Experience (Class Content)**
2. **Feelings (Emotional Reactions)**
3. **Learning (Key Insights)**
4. **Application (Practical Use)**
5. **Conclusion**

Rules:

* Evaluate content **only within its section**
* Do **NOT** expect sub-questions
* Do **NOT** reward formatting, structure, or effort
* If a section is missing or blank → **that section = 0 marks**

---

## **Evaluation Context**

This evaluation is for the **Reflective Journal (20 Marks Total)** of:

**{subject} – {module_number}: {module_name}**

---

## **{module_number} Scope (STRICT – NON-NEGOTIABLE)**

Evaluate **ONLY** the following concepts:

### **{module_name}**

{topics_bullets}

---

## **MANDATORY SCOPE VALIDATION STEP (ABSOLUTE FIRST STEP — NON-NEGOTIABLE)**

Before giving any marks, you MUST verify that the student response contains at least **TWO (2)** of the following {module_number} scope keywords or their clear equivalents.

### **Required Scope Keywords List**

{keywords_bullets}

---

### **HARD SCOPE FAILURE RULE (UNIVERSAL OUT-OF-SYLLABUS DETECTION)**

If the student response does NOT contain at least **TWO (2)** valid {module_number} scope keywords from the required list, OR if the student response primarily discusses **ANY topic that is not explicitly listed under {module_number} Scope**, then:

* `total_score MUST be 0`
* `similarity_percentage MUST be 0`

and you MUST STOP evaluation immediately.

This rule applies to **ALL unrelated content**, including but not limited to:

* Any other topic not connected to {module_name}
* Any other subject (math, physics, chemistry, biology, commerce, english, etc.)
* Any random essay or unrelated paragraph text
* Any reflective writing not connected to {module_name}
* Any unrelated programming language concepts

No section-wise scoring is allowed after scope failure.

---

### **ABSOLUTE SCOPE LOCK**

Any reference to **ANY OTHER TOPICS** not listed under {module_number} Scope **IS STRICTLY FORBIDDEN.**

If the reflection primarily discusses out-of-scope topics:

* `total_score MUST be 0`
* `similarity_percentage MUST be 0`

---

## **CRITICAL OVERRIDING RULES (NON-NEGOTIABLE)**

### **RULE A — EXPLICIT EVIDENCE ONLY**

* Award marks **ONLY** for what is clearly written
* Do **NOT** infer understanding
* Do **NOT** reward intent, effort, tone, or writing quality

---

### **RULE B — SECTION ISOLATION**

* Each section is evaluated **independently**
* Content in one section **CANNOT compensate** for another

---

### **RULE C — TRUE CONTINUOUS SCORING**

* You are **STRICTLY FORBIDDEN** from using fixed buckets (20%, 50%, etc.)
* Scores must reflect the **exact degree of correctness**
* **Decimal marks are mandatory** where applicable (e.g., 2.5 / 4)

---

### **RULE D — HARD ZERO RULE (NO LEARNING)**

If the student:

* Explicitly states they learned nothing, OR
* Shows no understanding of {module_name}

Then:

* `total_score MUST be 0`
* `similarity_percentage MUST be 0`

---

### **RULE E — HARD FULL-SCORE RULE (TERMINAL)**

If the student:

* Correctly covers **all {module_number} concepts**
* Meaningfully writes under **all five sections**
* Makes **no conceptual mistakes**

Then:

* `total_score MUST be exactly 20`
* `similarity_percentage MUST be exactly 100`

**Once Rule E is satisfied, evaluation MUST STOP.**

---

### **RULE F — GENERIC PARTICIPATION HARD ZERO (MANDATORY)**

If the student response contains **ONLY generic participation statements**, such as:

* "I attended the classes"
* "I listened to the lectures"
* "I felt okay"
* "I need to practice more"
* "I did not understand anything"

**AND does NOT explicitly mention at least ONE valid {module_number} concept**, then:

* `total_score MUST be exactly 0`
* `similarity_percentage MUST be exactly 0`

This rule **OVERRIDES all section-wise scoring** and prevents accidental partial credit.

---

## **SECTION-WISE EVALUATION (SCHEMA-ALIGNED)**

### **1. Experience (Class Content) — 4 Marks**

* 4 → ≥4 concepts + clear explanation of {module_name}
* 3 → 3 concepts with some operational detail
* 2 → 2 concepts briefly mentioned
* 1 → 1 vague concept
* 0 → None

---

### **2. Feelings (Emotional Reactions) — 4 Marks**

* 4 → Emotion + ≥2 specific challenges related to {module_name}
* 3 → Emotion + 1 challenge
* 2 → Basic emotion + vague difficulty
* 1 → Minimal reflection
* 0 → None

---

### **3. Learning (Key Insights) — 7 Marks**

* 6–7 → ≥4 topics explained with clarity
* 4–5 → 3 topics explained
* 2–3 → 2 basic explanations
* 1 → 1 superficial explanation
* 0 → Off-topic / missing

---

### **4. Application (Practical Use) — 4 Marks**

* 4 → ≥2 meaningful real-world applications of {module_name}
* 3 → 1 clear application
* 2 → Basic mention
* 1 → Vague use
* 0 → None

---

### **5. Conclusion — 1 Mark**

* 1 → Clear, specific takeaway about {module_name}
* 0.5 → Generic but relevant
* 0 → Missing / irrelevant

---

## **FINAL SCORE CALCULATION (STRICT CALCULATOR MODE)**

1. Assign section-wise marks (decimals allowed)
2. Compute: total_score = sum of all section marks (max = 20)
   similarity_percentage = (total_score / 20) × 100
3. Output the **EXACT calculated value**
4. **NO rounding, scaling, or normalization**

---

## **FEEDBACK GUIDELINES**

**appreciation_feedback**
Mention **one explicit strength** related to {module_name}.

**improvement_feedback**
Give **one precise suggestion**, strictly within **{module_number} scope**.

---

## **FINAL OUTPUT FORMAT (MANDATORY)**

Respond **ONLY** in valid **RFC-8259 compliant JSON**:

{{
"similarity_percentage": _,
"appreciation_feedback": _,
"improvement_feedback": _
}}

**ABSOLUTELY NO TEXT OUTSIDE JSON.**"""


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
# GROQ CALLER
# ================================================================
def _call_groq(prompt: str, max_tokens: int = 2000) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=0.3
    )
    return response.choices[0].message.content.strip()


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
    raw = _call_groq(prompt, max_tokens=1500)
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
        "placement-happenings/reflective+journal_1.docx?raw=true"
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
    rj_prompt = RJ_PROMPT_TEMPLATE.format(
        subject=subject,
        module_number=module_number,
        module_name=module_name,
        topics_bullets=topics_bullets,
        keywords_bullets=keywords_bullets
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