# Journal Generator — Full Setup & Execution Guide

## What This App Does
Upload any course syllabus (.docx) → Select a week (1–10) → Select journal type (RJ or RLJ) → Download a fully populated Excel (.xlsx) document with correct topics, prompts, model answers, and evaluation data.

---

## Project Structure
```
journal-generator/
├── backend/
│   ├── main.py                 ← FastAPI app (API routes)
│   ├── syllabus_parser.py      ← Extracts text from .docx
│   ├── ai_agent.py             ← Claude API calls (2 calls)
│   ├── excel_builder.py        ← openpyxl Excel generation
│   ├── template.xlsx           ← Base Excel template (DO NOT DELETE)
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

## Prerequisites (Install Once)

### 1. Python 3.10+
```bash
python --version   # Should show 3.10 or higher
```
Download from: https://www.python.org/downloads/

### 2. Node.js 18+
```bash
node --version     # Should show v18 or higher
npm --version      # Should show 9 or higher
```
Download from: https://nodejs.org/

### 3. Anthropic API Key
- Go to: https://console.anthropic.com/
- Create an account → API Keys → Create Key
- Copy your key (starts with `sk-ant-...`)

---

## STEP-BY-STEP EXECUTION

### ── STEP 1: Get the API Key ──────────────────────────────────

```bash
# Navigate to backend folder
cd journal-generator/backend

# Copy the env example
cp .env.example .env

# Open .env and paste your Anthropic API key
# ANTHROPIC_API_KEY=sk-ant-your-key-here
```

---

### ── STEP 2: Set Up Python Backend ───────────────────────────

```bash
# You should be in: journal-generator/backend/

# Create a virtual environment (keeps dependencies isolated)
python -m venv venv

# Activate it:
# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Your terminal should now show (venv) at the start

# Install all dependencies
pip install -r requirements.txt

# Verify installation (should show no errors)
python -c "import fastapi, anthropic, openpyxl, docx; print('All OK')"
```

---

### ── STEP 3: Load API Key into Environment ───────────────────

```bash
# On Mac/Linux:
export ANTHROPIC_API_KEY=sk-ant-your-key-here

# On Windows (Command Prompt):
set ANTHROPIC_API_KEY=sk-ant-your-key-here

# On Windows (PowerShell):
$env:ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

---

### ── STEP 4: Start the Backend Server ───────────────────────

```bash
# Make sure you're in: journal-generator/backend/
# Make sure (venv) is active

uvicorn main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Application startup complete.
```

**Test it works:**
Open browser → http://localhost:8000/health
Should show: `{"status":"ok","message":"Journal Generator API is running"}`

Also check interactive API docs: http://localhost:8000/docs

---

### ── STEP 5: Set Up React Frontend ──────────────────────────

**Open a NEW terminal window** (keep backend running in first terminal)

```bash
# Navigate to frontend folder
cd journal-generator/frontend

# Install Node dependencies (~2-3 minutes first time)
npm install

# Start the React development server
npm start
```

Browser will auto-open: http://localhost:3000

---

### ── STEP 6: Use the App ──────────────────────────────────────

1. **Upload Syllabus** — Click the upload area or drag & drop your .docx syllabus file
2. **Select Week** — Click the week number (W1 through W10)
3. **Select Journal Type** — Click "Reflective Journal" or "Reflective Lab Journal"
4. **Preview (Optional)** — Click "Preview Extracted Module" to verify Claude extracted the right module data
5. **Generate** — Click "Generate & Download Excel" — wait ~15 seconds — file downloads automatically

---

## API Endpoints Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Check if backend is running |
| POST | `/generate` | Generate Excel document |
| POST | `/extract-only` | Preview extracted module data |

### Test with curl:
```bash
# Health check
curl http://localhost:8000/health

# Extract only (preview)
curl -X POST http://localhost:8000/extract-only \
  -F "syllabus=@/path/to/your/syllabus.docx" \
  -F "week=10"

# Generate Excel
curl -X POST http://localhost:8000/generate \
  -F "syllabus=@/path/to/your/syllabus.docx" \
  -F "week=10" \
  -F "journal_type=RJ" \
  --output Week10_RJ.xlsx
```

---

## Troubleshooting

### "ANTHROPIC_API_KEY not set"
```bash
export ANTHROPIC_API_KEY=your-key-here
# Then restart: uvicorn main:app --reload
```

### "Module not found" errors
```bash
pip install -r requirements.txt
```

### "CORS error" in browser
Make sure backend is running on port 8000. Check `.env.example` — the frontend proxies to `localhost:8000`.

### "Template not found"
Make sure `template.xlsx` is in the `backend/` folder.

### React won't start
```bash
cd frontend
rm -rf node_modules
npm install
npm start
```

---

## How It Works (Flow)

```
1. User uploads syllabus.docx + selects Week 7 + RLJ
         ↓
2. python-docx extracts all text from the .docx
         ↓
3. Claude Call 1 (claude-sonnet-4-6):
   "Extract Module-VII data from this syllabus for week 7"
   → Returns: { module_name, topics[], lab_title, keywords[] }
         ↓
4. Claude Call 2 (claude-sonnet-4-6):
   "Generate RLJ model answer and evaluation prompts for Module-VII"
   → Returns: { model_answer, topics_covered, rj_prompt, rlj_prompt }
         ↓
5. openpyxl loads template.xlsx
   → Updates: ProjectLearningResources, ProjectPromptConfig, ProjectAIEvaluation, Courses
         ↓
6. FastAPI returns the .xlsx as a file download
         ↓
7. Browser auto-downloads the file
```

---

## Adding a New Syllabus

No code changes needed. Just upload any .docx syllabus in the UI. The pipeline works for:
- Physics, Chemistry, Mathematics
- Computer Science, Data Science
- Any subject with 10 modules + lab experiments

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Axios, Google Fonts |
| Backend | FastAPI, Python 3.10+ |
| AI | Anthropic Claude claude-sonnet-4-6 |
| Excel | openpyxl |
| Docx parsing | python-docx |
| Server | Uvicorn |
