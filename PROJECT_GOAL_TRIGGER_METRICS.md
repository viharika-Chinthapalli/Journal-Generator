# Journal Generator — Project Goal, Trigger & Metrics

**Organization:** Aurora University  
**Project:** Journal Generator (RJ & RLJ Automation)  
**Last updated:** 26 June 2026

---

## Project Goal

> **Automate the creation of Reflective Journals (RJ) and Reflective Lab Journals (RLJ) for Aurora University courses so they can be uploaded to the learning portal for student evaluation.**

---

## Goal in Detail

Aurora University is an educational institution that offers courses in different subjects — for example:

| Subject | Type |
|---------|------|
| **Mathematics** | Theory-focused |
| **Python (Programming)** | Theory + Lab |
| **Web (Web Development)** | Theory + Lab |

Each course is divided into **10-week terms**, and every week students must submit **Reflective Journals (RJ)** and sometimes **Reflective Lab Journals (RLJ)** to demonstrate they understand what they learned.

### What Are These Journals?

#### Reflective Journal (RJ)

A written response where students think deeply about the **theory/concepts** they learned that week.

- Based on the course syllabus topics for that week
- Example: *"In Python Week 1, students reflect on variables, data types, and operators"*

#### Reflective Lab Journal (RLJ)

A written response about **hands-on experiments/labs** they did that week.

- Based on the lab/practical section of the syllabus
- Example: *"In Python Week 1 Lab, students reflect on running their first Python program"*
- Only applies when the syllabus includes a lab section (e.g., Python, Web — not Maths)

---

## The Problem: Current Manual Process (TEDIOUS)

Creating **one journal assignment for ONE week** required:

1. Read the syllabus `.docx`
2. Create **9 Excel subsheets** from the RJ/RLJ template
3. Generate fresh UUIDs and keep them matched across sheets
4. Write sample answers the AI should use for evaluation
5. Configure AI evaluation settings (how to score student answers)
6. Prepare learning resources (content files showing what topics were covered)
7. Validate everything to ensure no mistakes
8. Upload to the learning portal
9. Export Excel files ready for portal upload

| Scope | Time |
|-------|------|
| **One week** (RJ or RLJ) | 2–4 hours |
| **Full 10-week course** (10 weeks × RJ + RLJ = 20 assignments) | 40–80 hours per subject |
| **3 subjects per term** (Math, Python, Web) | **120–240 hours per term** |

---

## The Solution: The Workflow App

Instead of doing all that manually, the **Journal Generator** app automates it.

### What Happens End-to-End

```
Teams request → Upload syllabus → Select week & type → App generates → Human reviews → Upload to portal → Test
```

#### Step 1: You Get a Request

You receive a message in the **Aurora – Reflective Journals** Teams channel with:

- Course name (e.g., *"Indian Heritage Course"*)
- Syllabus document (`.docx` file)
- Topic IDs from the team member

#### Step 2: Upload to the App

Open the Journal Generator app and:

1. Upload the `.docx` syllabus file
2. Select **Week 1–10**
3. Choose **RJ** (Reflective Journal) or **RLJ** (if the syllabus has a lab section)

The React UI walks through: **Upload Syllabus → Select Week → Journal Type → Generate**.

#### Step 3: App Generates Everything Automatically

Behind the scenes, the FastAPI backend runs a fixed pipeline:

##### 3a. Parse the Syllabus

- `syllabus_parser.py` reads the `.docx` file
- Groq AI (`ai_agent.py`) extracts for the selected week:
  - Subject name
  - Module number & title (Week 1 → Module-I … Week 10 → Module-X)
  - Individual topics (not merged comma strings)
  - Lab title & description (for RLJ)
  - Scope keywords for AI evaluation

**Example extraction (Python Week 1):**

| Field | Value |
|-------|-------|
| Subject | Python Programming |
| Module | Module-I |
| Topics | Variables, Data Types, Operators |
| Keywords | variable, datatype, operator, … |

##### 3b. Generate Unique IDs

- `excel_builder.py` creates **8+ unique UUIDs** that link together across all sheets
- Same IDs appear in `Units`, `Projects`, `ResourcesData`, `ProjectAIEvaluation`, etc.

##### 3c. Fill 9 Excel Sheets with Data

| Sheet | Purpose |
|-------|---------|
| `ResourcesData` | Resource hierarchy & IDs |
| `ResourceSchedule` | Scheduling metadata |
| `Topics` | Course topic definitions |
| `Courses` | Course-level config |
| `Units` | Weekly unit / module |
| `Projects` | Journal project definition |
| `ProjectPromptConfig` | AI evaluation prompt |
| `ProjectLearningResources` | Learning content (markdown) |
| `ProjectAIEvaluation` | Model answer & scoring config |

Templates used: `rj_template.xlsx` (RJ) · `rlj_template.xlsx` (RLJ)

##### 3d. AI Generates Smart Content

- **Evaluation prompt** — strict rubric with scope validation, section scoring, and model-answer comparison rules
- **Learning resource markdown** — what students should have learned that week
- **Model answer** — sample response the platform AI uses as a reference for scoring

##### 3e. Validate Everything

`validator.py` checks before export:

- Syllabus is not empty (< 100 chars → rejected)
- All required extraction fields present (subject, module, topics, keywords, lab fields)
- Prompts ≥ 50 characters, no unfilled `{placeholders}`
- Model answer ≥ 100 characters
- UUID consistency across sheets (enforced in `excel_builder.py`)

Optional: **Preview Extracted Module** in the UI before generating.

#### Step 4: Download & Review

- Download populated `.xlsx` (ready for portal import)
- A copy is saved locally under `Desktop/journal_outputs`
- Content team reviews before upload

#### Step 5: Upload to Learning Portal

Manual upload of the Excel file to Beta, then Production (not automated by the app today).

#### Step 6: Test Using All Scenarios

Verify on the platform:

- Students can submit answers
- AI evaluation returns expected score format (see Success Metrics below)

---

## Trigger (When Does the Workflow Start?)

The workflow starts when **all three** are present:

| Trigger | Source |
|---------|--------|
| Course name | Teams message in **Aurora – Reflective Journals** channel |
| Syllabus `.docx` | Attached to the Teams message or shared drive |
| Topic IDs | Provided by the team member |

**Action that starts the app:** Upload the syllabus to the Journal Generator → select week & journal type → click **Generate**.

**API entry points:**

| Endpoint | When used |
|----------|-----------|
| `POST /generate` | One week + one journal type (UI default) |
| `POST /generate-all` | All 10 weeks, RJ + RLJ where applicable (API only; not in UI yet) |
| `POST /preview` | Preview extraction before generating |
| `POST /subject-type` | Auto-detect if syllabus has lab (hides RLJ for theory-only subjects) |

---

## Success Metrics (How Do We Know It Worked?)

| # | Metric | How to verify |
|---|--------|---------------|
| ✅ | Excel file generated with correct data | File downloads; opens without corruption |
| ✅ | All 9 sheets populated | Open `.xlsx`; confirm every sheet has data |
| ✅ | UUIDs generated and cross-referenced correctly | `unit_id` = `project_id` = `resource_id` across linked sheets |
| ✅ | AI prompts created for evaluation | `ProjectPromptConfig` has full prompt; no `{placeholders}` left |
| ✅ | File uploaded to learning portal successfully | Beta/Production import completes with zero errors |
| ✅ | Students can upload answers | End-to-end test on portal |
| ✅ | AI evaluation returns scores | **RJ:** 0%, 20%, 50%, 100% buckets · **RLJ:** 0%, 25%, 50%, 75%, 100% buckets |

### Automated evals (built into the project)

| ID | Name | Pass criteria |
|----|------|---------------|
| **E1** | Topic extraction | ≥ 3 separate topics; correct module for selected week |
| **E2** | Prompt integrity | No unfilled placeholders; prompt ≥ 50 chars |
| **E3** | Excel / UUID integrity | All 9 sheets populated; IDs consistent |
| **E4** | Model answer quality | ≥ 100 chars; relevant to module topics |
| **E5** | Speed | Single file completes in **< 30 seconds** |
| **E6** | Human acceptance | Content team: *"Uploadable with minor or no edits"* |

### Time savings target

| Before | After |
|--------|-------|
| 2–4 hours per week per journal | ~15 sec generation + ~1 min review |
| 40–80 hours per subject | ~5–10 min (bulk via repeated runs or `/generate-all`) |

---

## Failure Metrics (What Indicates a Problem?)

| # | Failure | Symptom / detection |
|---|---------|---------------------|
| ❌ | Syllabus empty or unreadable | API returns 400: *"Syllabus file appears empty or unreadable"* |
| ❌ | Excel generation fails | Missing sheets, corrupted file, or 500 error |
| ❌ | UUID mismatches across sheets | Platform import fails; manual ID audit fails |
| ❌ | AI prompt validation fails | Unfilled `{placeholders}`; prompt too short (< 50 chars) |
| ❌ | File upload to portal fails | Import errors on Beta/Production |
| ❌ | AI evaluation wrong score format | Scores don't match expected RJ/RLJ buckets |
| ❌ | Student answers not evaluated | Submissions stuck or return no score |

### Known failure examples (from real runs)

| Failure | Impact | Fix |
|---------|--------|-----|
| Topics merged into one string (*"Lists, Matrix, transpose"*) | Weak prompt & model answer | Tighten extraction patterns in `ai_agent.py` (E1) |
| RLJ generated for theory-only subject (Maths) | Wrong journal type loaded | `subject-type` API + UI hides RLJ when no lab detected |
| Model answer too short | Validator rejects before export | Re-run generation or tune Groq prompts |

---

## Why Workflow, Not Agent?

This project is intentionally built as a **workflow** — fixed steps in a fixed order — not a free-form agent that decides its own path.

| | **Workflow** | **Agent** |
|---|-------------|-----------|
| **Behavior** | Fixed steps in order | Decides what to do itself |
| **Input** | You tell it: *"Do A, then B, then C"* | You say: *"Achieve this goal"* → it figures out how |
| **Output** | Same input = same output | Same input = different approach each time |
| **This project** | Parse → Extract → Generate → Build → Validate → Download | ❌ App would not decide *"should I extract or build first?"* |
| **Analogy** | Like a recipe — follow steps exactly | Like a chef — adapts based on ingredients & goals |

### How the codebase reflects this

```
parse_docx()  →  extract_module_data()  →  validate_extracted()
      →  generate_journal_content()  →  validate_content()  →  build_excel()
```

Every run follows this pipeline in `main.py` (`_generate_week_file`). AI (Groq) is used **inside** specific steps (extraction & content writing), but the **orchestration** is workflow-driven, not agent-planned.

> **Note:** AI steps add judgment (topic splitting, prompt wording) where syllabus formats vary. The workflow shell keeps generation predictable and repeatable.

---

## Human Handoff (By Design)

The workflow automates **preparation**, not **publishing**:

| Automated | Human |
|-----------|-------|
| Syllabus parsing & topic extraction | Final approval before portal upload |
| UUID generation & sheet population | Quality judgment on edge cases |
| Prompt & model answer drafting | Beta → Production go-live decision |
| Validation & file export | Relationship with content team |

---

## One-Line Summary

> A fixed AI-powered workflow that takes an Aurora syllabus, generates platform-ready RJ/RLJ Excel files with matched UUIDs and evaluation config, and cuts **2–4 hours per week** down to **~15 seconds** — with humans reviewing before upload.

---

*Journal Generator — Project Goal, Trigger & Metrics — v1.0*
