from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import traceback

from syllabus_parser import parse_docx
from ai_agent import extract_module_data, generate_journal_content
from excel_builder import build_excel

app = FastAPI(title="Journal Generator API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "message": "Journal Generator API is running"}


@app.post("/generate")
async def generate(
    syllabus: UploadFile = File(...),
    week: int = Form(...),
    journal_type: str = Form(...),  # "RJ" or "RLJ"
):
    # Validate inputs
    if week < 1 or week > 10:
        raise HTTPException(status_code=400, detail="Week must be between 1 and 10")
    if journal_type not in ("RJ", "RLJ"):
        raise HTTPException(status_code=400, detail="journal_type must be 'RJ' or 'RLJ'")
    if not syllabus.filename.endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are supported")

    try:
        # Step 1: Parse syllabus docx
        file_bytes = await syllabus.read()
        syllabus_text = parse_docx(file_bytes)

        if len(syllabus_text) < 100:
            raise HTTPException(status_code=400, detail="Syllabus file appears empty or unreadable")

        # Step 2: Claude Call 1 — Extract module data for the week
        extracted = extract_module_data(syllabus_text, week)

        # Step 3: Claude Call 2 — Generate journal content
        content = generate_journal_content(extracted, journal_type)

        # Step 4: Build Excel
        output_path = build_excel(extracted, content, journal_type, week)

        subject_slug = extracted["subject_name"].replace(" ", "_")[:30]
        filename = f"{subject_slug}_Week{week}_{journal_type}.xlsx"

        return FileResponse(
            path=output_path,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=filename,
        )

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")



@app.post("/subject-type")
async def subject_type(
    syllabus: UploadFile = File(...),
):
    """
    Reads the syllabus and returns whether it has a lab component.
    Maths and other theory-only subjects have no lab section.
    Frontend uses this to show/hide the RLJ option in Step 3.

    Returns:
        { "has_lab": true }   -- show both RJ and RLJ options
        { "has_lab": false }  -- show only RJ option (maths / theory-only)
    """
    if not syllabus.filename.endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are supported")

    file_bytes = await syllabus.read()
    syllabus_text = parse_docx(file_bytes)

    # A subject has a lab if its syllabus contains a laboratory/experiments section.
    text_lower = syllabus_text.lower()
    lab_keywords = [
        "laboratory",
        "list of experiments",
        "lab experiments",
        "lab session",
        "practical",
        "week 1:",
        "week 2:",
    ]
    has_lab = any(kw in text_lower for kw in lab_keywords)

    return {"has_lab": has_lab}


@app.post("/extract-only")
async def extract_only(
    syllabus: UploadFile = File(...),
    week: int = Form(...),
):
    """Preview what module data will be extracted — useful for debugging."""
    if not syllabus.filename.endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are supported")

    file_bytes = await syllabus.read()
    syllabus_text = parse_docx(file_bytes)
    extracted = extract_module_data(syllabus_text, week)
    return extracted