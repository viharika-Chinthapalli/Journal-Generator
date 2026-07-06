# Executive Learning Plan (ELP)
## Journal Generator — Aurora University RJ & RLJ Automation

| Field | Value |
|-------|-------|
| **Participant** | Viharika CH |
| **Project** | Journal Generator |
| **Organization** | Aurora University (content / LMS loading) |
| **Session** | Building LLM Agents for Your Current Work — Session 1 → 2 |
| **ELP Created** | 25 June 2026 |
| **ELP Status** | 🟡 In Progress — **completing this ELP is today's EOD goal** |

---

## Part 1 — Project Goal (Entire Initiative)

### Problem statement

Creating **Reflective Journals (RJ)** and **Reflective Lab Journals (RLJ)** for Aurora University is a manual, repetitive process. For each subject and term, the team must:

1. Read the course syllabus
2. Map each week (1–10) to the correct module
3. Update **9 platform Excel sheets** (Courses, Units, Projects, Topics, prompts, learning resources, evaluations, etc.)
4. Generate and match **UUIDs** across sheets
5. Write **evaluation prompts**, **learning resource content**, and **model answers**
6. Validate data and prepare files for **Beta / Production** upload

**Current cost:** ~90 minutes per week per journal type · **~15–20 hours per subject** (10 weeks × RJ + RLJ).

### Project goal (full initiative)

> Build an **AI-powered agent** that takes a syllabus (`.docx`) as input and automatically generates **platform-ready Excel configurations** — with correct topics, IDs, prompts, learning resources, and evaluation data — so content preparation drops from **hours/days to minutes**, while humans retain review and upload accountability.

### Expected outcome (end state)

| Metric | Before | Target |
|--------|--------|--------|
| Time per week / journal | ~90 min | ~15 sec generation + ~1 min review |
| Time per full subject | ~15–20 hrs | ~5–10 min (bulk) |
| UUID / sheet errors | Frequent manual mistakes | Automated, consistent every run |
| Prompt / content quality | Varies by author | Consistent structure; human approves |
| Subjects per term | Limited by capacity | Scalable across all subjects |

### Success definition ("done" for the full project)

- [ ] Agent generates uploadable `.xlsx` for any Aurora syllabus (weeks 1–10, RJ + RLJ where applicable)
- [ ] Eval suite passes **≥90%** on extraction, prompts, Excel integrity
- [ ] Content team approves **≥4/5** sample files without major rewrites
- [ ] Files load successfully into **Beta**, then **Production**
- [ ] Documented runbook for content team (no engineering required for daily use)

---

## Part 2 — Why Agent? Why Not Something Else?

### Pattern comparison

| Pattern | How it works | Fits this project? |
|---------|--------------|-------------------|
| **Chatbot** | One prompt → one response. No tools. Same every time. | ❌ **No** — we need files, multi-step pipeline, and structured Excel output, not a single text reply |
| **Workflow** | Trigger → fixed steps → output. Rule-based, predictable. | 🟡 **Partial** — sheet population is fixed, but content varies per syllabus |
| **Agent** | Goal → plan → act → check → repeat until done. Uses tools, adapts. | ✅ **Yes** — goal is clear, path varies per syllabus, needs AI + file tools + validation |

### Decision: Workflow + Agent hybrid

```
┌──────────────┐    ┌─────────────────────────┐    ┌──────────────┐    ┌─────────┐
│  WORKFLOW    │    │  AGENT (AI steps)       │    │  WORKFLOW    │    │  HUMAN  │
│  Parse .docx │ →  │  Extract topics (Groq)  │ →  │  Build Excel │ →  │  Review │
│              │    │  Generate content       │    │  Validate    │    │  Upload │
└──────────────┘    └─────────────────────────┘    └──────────────┘    └─────────┘
```

- **Workflow** handles reliable, repeatable steps (parse file, write sheets, generate UUIDs)
- **Agent** handles variable, judgment-heavy steps (topic extraction, prompt writing, model answers)
- **Human** handles accountability (approve before platform publish)

### Why NOT only a chatbot?

| Reason | Explanation |
|--------|-------------|
| Multi-step | 5+ steps; chatbot can't chain tools |
| File output | Need `.xlsx`, not text in chat |
| Consistency | UUID matching across 9 sheets requires code, not conversation |
| Repeatability | Same process for 10 weeks × 2 types |

### Why NOT only a workflow (no AI)?

| Reason | Explanation |
|--------|-------------|
| Syllabus formats vary | Rules can't parse every module layout |
| Content creation | Prompts and model answers need language generation |
| Topic granularity | "Split comma lists into individual concepts" needs reasoning |

### Why NOT replace humans?

| Humans keep | Agents handle |
|-------------|---------------|
| Final approval before upload | Data extraction & drafting |
| Stakeholder accountability | UUID generation & sheet population |
| Quality judgment on edge cases | Repetitive multi-step coordination |
| Relationship with content team | Consistent process every run |

**Rule applied:** *Automate preparation first, not irreversible decisions.*

---

## Part 3 — 6-Point Agent Fit Checklist

| # | Criterion | Evidence for Journal Generator | ✓ |
|---|-----------|------------------------------|---|
| 1 | **Repeated often** | Every term, every subject, 10 weeks × 2 journal types | ✅ |
| 2 | **Multi-step** | Parse → extract → generate → validate → Excel → download | ✅ |
| 3 | **Clear output** | Populated `.xlsx` with 9 sheets, matched UUIDs, uploadable | ✅ |
| 4 | **Uses tools/data** | `.docx`, Groq API, `rj_template.xlsx`, `rlj_template.xlsx` | ✅ |
| 5 | **Success measurable** | Evals E1–E6 (topics, prompts, sheets, speed, human review) | ✅ |
| 6 | **Human review possible** | Preview step + content team sign-off before upload | ✅ |

**Verdict:** ✅ Strong agent candidate — proceed.

---

## Part 4 — Agent Anatomy (This Project)

| Component | Definition | Journal Generator implementation |
|-----------|------------|----------------------------------|
| **1. Goal** | What outcome? | Syllabus in → platform-ready RJ/RLJ Excel out |
| **2. Instructions** | Rules & boundaries | Prompt templates in `ai_agent.py` (module mapping, topic rules, Kolb for RLJ) |
| **3. Tools** | APIs, files, systems | `syllabus_parser.py`, Groq, `excel_builder.py`, `validator.py` |
| **4. Memory / Context** | State & relevant info | Full syllabus text + selected week + journal type per run |
| **5. Verification** | Checks & evals | `validator.py`, prompt placeholder checks, Preview UI |
| **6. Human handoff** | Escalation / approval | Content team reviews Excel before Beta/Production load |

### Agent loop (mapped)

| Step | This project |
|------|--------------|
| **Goal** | Generate Week N RJ or RLJ for Aurora platform |
| **Plan** | Parse docx → extract module → generate content → build sheets |
| **Act** | Groq API calls + openpyxl writes |
| **Observe** | Extracted JSON, prompts, Excel file |
| **Check** | Validator + optional Preview |
| **Repeat / Finish** | Next week/type, or `/generate-all` for full subject → download |

---

## Part 5 — Pilot Task (Session 1 Activity)

### Repeated task

Generate RJ and RLJ platform import Excel files for Aurora University courses.

### Current manual steps

| Step | Action | Time |
|------|--------|------|
| 1 | Open syllabus, find Week N module | 15 min |
| 2 | Copy topics into sheets | 10 min |
| 3 | Create UUIDs across 9 sheets | 10 min |
| 4 | Write evaluation prompt | 20 min |
| 5 | Write learning resource markdown | 25 min |
| 6 | Write model answer | 20 min |
| 7 | Spot-check IDs and content | 15 min |
| **Total** | **Per week, per journal type** | **~90–115 min** |

### Tools & data required

| Tool / Data | Purpose |
|-------------|---------|
| Course syllabus (`.docx`) | Source of modules, topics, lab info |
| `rj_template.xlsx` | RJ platform template |
| `rlj_template.xlsx` | RLJ platform template |
| Groq API (`GROQ_API_KEY`) | AI extraction & content generation |
| FastAPI backend | Orchestration |
| React frontend | User interface |

### Expected output

One `.xlsx` file per week per journal type containing populated sheets:

`ResourcesData` · `ResourceSchedule` · `Topics` · `Courses` · `Units` · `Projects` · `ProjectPromptConfig` · `ProjectLearningResources` · `ProjectAIEvaluation`

### Pain points

| Pain | Impact |
|------|--------|
| 15–20 hrs per subject | Blocks term rollout capacity |
| UUID mismatches | Platform import failures |
| Inconsistent prompts | Rework by content team |
| Copy-paste from syllabus | Errors, fatigue |
| RLJ on non-lab subjects | Wrong journal type generated |

### Where the agent helps

| Manual step | Agent |
|-------------|-------|
| Find & extract topics | ✅ AI extraction |
| Generate UUIDs | ✅ `excel_builder.py` |
| Write prompts & content | ✅ AI generation |
| Populate 9 sheets | ✅ Automated |
| Final upload decision | ❌ Human (by design) |

### Real failure example (for Session 2)

> **What failed:** Topics returned as one merged string — `"Lists, Matrix Operations, transpose"` — instead of 3 separate concepts.  
> **Impact:** Weak evaluation prompt, poor model answer, content team rework.  
> **Root cause:** Syllabus used comma-separated format (Pattern 3); extraction prompt needed tightening.  
> **Fix:** Patterns 1–14 in `ai_agent.py` + eval case E1.

---

## Part 6 — Evaluation Plan

### Eval definitions

| ID | Name | What to test | Pass criteria |
|----|------|--------------|---------------|
| **E1** | Extraction accuracy | Topics match syllabus for selected week | ≥3 separate topics; correct module number |
| **E2** | Prompt integrity | RJ/RLJ evaluation prompt | No unfilled `{placeholders}`; ≥50 characters |
| **E3** | Excel integrity | Generated `.xlsx` | All 9 sheets populated; UUIDs consistent across sheets |
| **E4** | Model answer | AI evaluation sample | ≥100 chars; relevant to module topics |
| **E5** | Speed | End-to-end generation | Single file completes in **< 30 seconds** |
| **E6** | Human acceptance | Content team review | "Uploadable with minor or no edits" |

### Golden test set (v1 — 5 cases)

| # | Subject type | Week | Journal | Notes |
|---|--------------|------|---------|-------|
| 1 | Python (with lab) | 1 | RJ | Module-I extraction |
| 2 | Python (with lab) | 3 | RLJ | Lab title from syllabus |
| 3 | Maths (no lab) | 2 | RJ | RLJ must be hidden/disabled |
| 4 | DBMS (with lab) | 5 | RLJ | Kolb structure in model answer |
| 5 | Any | 10 | RJ | Module-X mapping |

### Pass rate targets

| Phase | Target |
|-------|--------|
| EOD 25 June (today) | ≥80% on E1–E4 |
| End of Week 1 | ≥90% on E1–E4 |
| Before Beta | E6 ≥ 4/5 human approvals |
| Before Production | Zero critical import errors |

---

## Part 7 — Today's Goal (25 June 2026 EOD)

### Primary goal of the day

> **Complete this ELP and prove the agent with one real end-to-end run.**

Creating and filling this ELP document **is** the Session 1 deliverable. Code already exists; today is about **clarity, validation, and evidence**.

### EOD checklist

| # | Task | Time | Done |
|---|------|------|------|
| 1 | Complete ELP Parts 1–10 (this document) | 60 min | ☐ |
| 2 | Backend running — `GET /health` → 200 | 5 min | ✅ |
| 3 | Frontend running — `localhost:3000` | 5 min | ✅ |
| 4 | Upload **1 real Aurora syllabus** | 2 min | ☐ |
| 5 | Generate **Week 1 RJ** → download Excel | 5 min | ☐ |
| 6 | Generate **Week 1 RLJ** (if lab subject) | 5 min | ☐ |
| 7 | Verify 9 sheets + UUID consistency | 20 min | ☐ |
| 8 | Run Preview for Weeks 1, 5, 10 | 15 min | ☐ |
| 9 | Score evals E1–E5 (scorecard below) | 20 min | ☐ |
| 10 | Name output reviewer | 5 min | ☐ |
| 11 | Document 1 failure example (Part 5) | 10 min | ☐ |

**EOD deliverables:**
1. ✅ Completed `ELP.md`
2. ☐ 1–2 working Excel files from real syllabus
3. ☐ Filled eval scorecard
4. ☐ Reviewer identified
5. ☐ Ready for Session 2

### Today's hour plan

| Hour | Focus | Output |
|------|-------|--------|
| **H1** | Finish ELP + first generation | ELP draft + 1 RJ file |
| **H2** | Quality check | Sheet/UUID verification |
| **H3** | Evals | E1–E5 scorecard filled |
| **H4** | Session 2 prep | Reviewer named, failure example written |

---

## Part 8 — EOD Eval Scorecard

```
Date:              25 June 2026
Subject tested:    _______________________________
Syllabus file:     _______________________________
Output reviewer:   _______________________________  (name + role)

── GENERATION ──────────────────────────────────
  Week 1 RJ:        PASS / FAIL     Time: _____ sec
  Week 1 RLJ:        PASS / FAIL     Time: _____ sec   (N/A if no lab)

── EVALS ────────────────────────────────────────
  E1 Topic extraction:     PASS / FAIL
  E2 Prompt integrity:     PASS / FAIL
  E3 Excel / UUIDs:        PASS / FAIL
  E4 Model answer:         PASS / FAIL
  E5 Speed (< 30 sec):     PASS / FAIL

── FAILURE EXAMPLE ──────────────────────────────
  What failed:   _______________________________________________
  Impact:        _______________________________________________
  Next fix:      _______________________________________________

── EOD ──────────────────────────────────────────
  ELP complete:           YES / NO
  EOD goal met:           YES / NO
  Blockers for tomorrow:  _____________________________________
```

---

## Part 9 — Entire Project Roadmap

### Phase 0 — Session 1 (25 June) ← TODAY

| Goal | Deliverable |
|------|-------------|
| Complete ELP | This document |
| Prove 1 end-to-end run | 1–2 Excel files + scorecard |
| Session 2 prep | Reviewer + failure example |

### Phase 1 — Stabilize (26 Jun – 2 Jul)

| Goal | Evals | Est. time |
|------|-------|-----------|
| Wire **Generate All Weeks** to UI | E3 on full ZIP | 4 hrs |
| Expand golden set to 15 cases | E1–E4 ≥ 90% | 3 hrs |
| Fix top 3 extraction failures | Re-run suite | 4 hrs |
| Bulk generation progress indicator | UX | 2 hrs |

### Phase 2 — Quality (3–9 Jul)

| Goal | Evals | Est. time |
|------|-------|-----------|
| Content team reviews 5 files | E6 ≥ 4/5 | 1 day |
| Prompt tuning for weak weeks | E2 pass rate ↑ | 6 hrs |
| Upload runbook for content team | — | 2 hrs |

### Phase 3 — Platform (10–16 Jul)

| Goal | Evals | Est. time |
|------|-------|-----------|
| Beta upload — 2 subjects | Zero import errors | 1 day |
| Log manual vs agent time savings | ≥10× proven | 1 hr |

### Phase 4 — Scale (17–23 Jul)

| Goal | Evals | Est. time |
|------|-------|-----------|
| All term subjects generated | E3 per subject | Ongoing |
| Production rollout | No critical bugs | — |
| Handoff & training | Content team self-sufficient | 2 hrs |

---

## Part 10 — Session 2 Prep

Bring these to Session 2:

| Required item | Your answer |
|---------------|-------------|
| **Scoped use case** | Generate RJ/RLJ Excel for 1 Aurora subject, all 10 weeks |
| **Tools / data list** | `.docx`, Groq, RJ/RLJ templates, FastAPI, React, validator |
| **1–2 failure examples** | Merged topics; RLJ on non-lab subject |
| **Output reviewer** | _________________ (fill on EOD) |

### Session 2 will design

| Part 1 | Part 2 |
|--------|--------|
| Task definition (finalize) | Instructions & prompt tuning |
| Evaluation set (5 → 20) | Guardrails & validator rules |
| Rubrics | Escalation (reject & retry) |
| Architecture decisions | Rollout plan (Beta → Production) |
| Tool integrations | Memory (cache syllabus per session) |

---

## Part 11 — Key Questions (ELP Worksheet)

| Question | Answer |
|----------|--------|
| What decision will the agent make? | Which topics belong to Week N; how to phrase prompts, learning content, and model answers |
| What tools does it need? | Docx parser, Groq LLM, Excel templates, validator |
| How is success measured? | Evals E1–E6; generation time; human approval rate |
| Where do humans review? | Preview UI + content team before platform upload |
| What is irreversible? | Publishing to Production — **human only** |
| What level of AI maturity? | L1 Prompt ✅ · L2 Context ✅ · L3 Harness 🟡 (evals in progress) |

---

## One-Line Summary

> An AI agent that takes a syllabus, plans and executes extraction + content generation using Groq and Excel tools, validates output, and produces platform-ready journal files — cutting ~90 min/week to ~15 seconds, with humans reviewing before upload.

---

*ELP v1.0 — Journal Generator — 25 June 2026*
