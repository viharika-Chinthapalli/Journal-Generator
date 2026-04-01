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
│   ├── ai_agent.py             ← GROQ API Call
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


