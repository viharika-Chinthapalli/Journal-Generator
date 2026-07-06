# Journal Generator — Full Setup & Execution Guide

## Goal (Simple Explanation)

Creating Reflective Journals (RJ) and Reflective Lab Journals (RLJ) for Aurora University is a manual process: read the syllabus, update multiple sheets, create IDs, generate prompts, update learning resources, configure evaluations, and prepare files for loading into the platform.

This application is an **AI-powered workflow** that takes a syllabus (`.docx`) as input and automatically generates platform-ready Excel configurations with minimal manual effort.

### What the application does today

| Step | Capability |
|------|------------|
| **Read syllabus & identify weekly topics** | Parses the `.docx` file and uses Groq AI to extract subject name, module title, individual topics, lab details, and keywords for the **selected week** (Week 1 → Module-I … Week 10 → Module-X). |
| **Create RJ / RLJ configurations** | Generates one configuration per run. The user picks **one week (1–10)** and **one journal type** (RJ or RLJ). RLJ is only available when the syllabus contains a lab section (detected automatically). |
| **Populate sheets & generate IDs** | Fills all required template sheets — `ResourcesData`, `ResourceSchedule`, `Topics`, `Courses`, `Units`, `Projects`, `ProjectPromptConfig`, `ProjectLearningResources`, `ProjectAIEvaluation` — with fresh, cross-matched UUIDs. |
| **Create prompts & learning resources** | AI generates the evaluation prompt, learning-resource markdown content, and a model answer tailored to that week’s module and topics. |
| **Validate generated data** | Checks file format and syllabus length, validates extracted fields and generated content before export, validates prompt placeholders before AI calls, and offers an optional **Preview Extracted Module** step in the UI. |
| **Prepare final files** | Downloads a populated `.xlsx` file ready for manual import into the platform. A copy is also saved locally under `Desktop/journal_outputs`. |

### Current scope & limitations

- The **web UI generates one week and one journal type per run**. To cover all 10 weeks (and both RJ + RLJ where applicable), repeat the flow for each combination (~10–20 runs per subject).
- The backend also exposes a `/generate-all` API endpoint that can produce a ZIP of all weeks in one call, but this is **not wired into the frontend UI** yet.
- There is **no automated Beta/Production deployment** — the output is Excel files for manual upload.
- Requires a **GROQ API key** in `backend/.env`.

### Expected outcome

Reduce per-week content preparation from manual spreadsheet editing (hours per subject) to roughly **~15 seconds of AI generation per file**, while keeping IDs, prompts, learning resources, and evaluations consistent across subjects and terms.

---

## What This App Does (Quick Start)

Upload a course syllabus (`.docx`) → Select a week (1–10) → Select journal type (RJ or RLJ) → Download a fully populated Excel (`.xlsx`) with correct topics, prompts, model answers, and evaluation data.

---

## Project Structure
```
journal-generator/
├── backend/
│   ├── main.py                 ← FastAPI app (API routes)
│   ├── syllabus_parser.py      ← Extracts text from .docx
│   ├── ai_agent.py             ← GROQ API Call
│   ├── excel_builder.py        ← openpyxl Excel generation
│   ├── rj_template.xlsx        ← RJ Excel template (DO NOT DELETE)
│   ├── rlj_template.xlsx       ← RLJ Excel template (DO NOT DELETE)
│   ├── validator.py            ← Pre-export data validation
│   ├── requirements.txt        ← Python dependencies
│   └── .env.example            ← Copy to .env and add API key
└── frontend/
    ├── src/
    │   ├── App.jsx             ← Main UI component
    │   ├── index.js            ← React entry point
    │   └── index.css           ← Styles
    ├── public/
    │   └── index.html
    └── package.json            ← Node dependencies
```

---

### NOTE: 
 
Please Create your own GROQ API KEY to run it in your local. Add the API key to .env file here journal-generator/backend/.env

Example: GROQ_API_KEY=gsk_your_key_here
## STEP-BY-STEP EXECUTION

Step 1 — Go to backend folder

Navigate to -> cd journal-generator/backend

Step 2 — Create virtual environment (only first time)

python3 -m venv venv

Step 3 — Activate virtual environment

source venv/bin/activate

Step 4 — Install dependencies (only first time)

pip install fastapi uvicorn python-docx openpyxl python-multipart python-dotenv groq

Step 5 — Create .env file (only first time)


echo "GROQ_API_KEY=gsk_your_key_here" > .env 

Step 6 — Run the server

uvicorn main:app --reload --port 8000

Every time after that, just run: 

cd journal-generator/backend
source venv/bin/activate
uvicorn main:app --reload --port 8000

To verify it's running, open a new terminal tab and run:

http://localhost:8000/health

You should see:
json
{"status": "ok", "message": "Journal Generator API is running"}

Step 1 — Go to frontend folder

cd journal-generator/frontend

Step 2 — Install dependencies (only first time)

npm install

Step 3 — Start the app

npm start

Browser automatically opens at http://localhost:3000


### Use the App 

1. **Upload Syllabus** — Click the upload area or drag & drop your .docx syllabus file
2. **Select Week** — Click the week number (W1 through W10)
3. **Select Journal Type** — Click "Reflective Journal" or "Reflective Lab Journal"
4. **Preview (Optional)** — Click "Preview Extracted Module" to verify extracted the right module data
5. **Generate** — Click "Generate & Download Excel" — wait ~15 seconds — file downloads automatically.


