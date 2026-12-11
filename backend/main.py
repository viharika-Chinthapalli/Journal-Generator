from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, UploadFile, File, Form, HTTPException

from typing import List, Optional

from pydantic import BaseModel

from fastapi.responses import FileResponse, JSONResponse

from fastapi.staticfiles import StaticFiles

from fastapi.middleware.cors import CORSMiddleware

import os

import asyncio

import traceback

import uuid

import zipfile



from syllabus_parser import parse_docx, parse_syllabus, is_syllabus_file, ensure_course_syllabus

from ai_agent import (
    extract_course_subject,
    extract_module_data,
    generate_journal_content,
    list_syllabus_module_names,
)

from excel_builder import build_excel, build_assignments_excel

from sheets_builder import build_google_sheet, build_assignments_google_sheet, google_sheets_configured

from validator import validate_extracted, validate_content, validate_assignment_content

from assignment_agent import (
    derive_course_context_from_module_texts,
    parse_assignment_documents,
    extract_assignment_modules,
    generate_assignment_content,
    required_module_weeks,
)



LAB_KEYWORDS = [

    "laboratory",

    "list of experiments",

    "lab experiments",

    "lab session",

    "practical",

    "week 1:",

    "week 2:",

]





def _detect_lab(syllabus_text: str) -> bool:

    text_lower = syllabus_text.lower()

    return any(kw in text_lower for kw in LAB_KEYWORDS)



def _require_course_module(syllabus_text: str, min_len: int = 100) -> None:

    if len(syllabus_text) < min_len:

        raise HTTPException(status_code=400, detail="Syllabus file appears empty or unreadable")

    try:

        ensure_course_syllabus(syllabus_text)

    except ValueError as e:

        raise HTTPException(status_code=400, detail=str(e))





def _parse_load_target(load_mode: str, parent_resource_id: str) -> tuple[str, str]:
    mode = (load_mode or "new_topic").strip().lower()
    if mode not in ("new_topic", "existing_topic"):
        raise HTTPException(
            status_code=400,
            detail="load_mode must be 'new_topic' or 'existing_topic'",
        )
    parent = parent_resource_id.strip()
    if not parent:
        label = "Course ID" if mode == "new_topic" else "Topic ID"
        raise HTTPException(
            status_code=400,
            detail=f"{label} is required (parent_resources in ResourcesData)",
        )
    return mode, parent



def _generate_week_file(

    syllabus_text: str,

    week: int,

    journal_type: str,

    output_format: str = "google",

    template_doc_url: str | None = None,

    sample_solution_url: str | None = None,

    load_mode: str = "new_topic",

    parent_resource_id: str | None = None,

):

    extracted = extract_module_data(syllabus_text, week)
    course_subject = extract_course_subject(syllabus_text)
    if course_subject:
        extracted["subject_name"] = course_subject

    validate_extracted(extracted, week)

    content = generate_journal_content(
        extracted,
        journal_type,
        template_doc_url=template_doc_url,
        sample_solution_url=sample_solution_url,
        syllabus_text=syllabus_text,
    )

    validate_content(content, journal_type)



    if output_format == "google":

        result = build_google_sheet(
            extracted,
            content,
            journal_type,
            week,
            load_mode=load_mode,
            parent_resource_id=parent_resource_id,
        )

        return result, extracted



    output_path, _ = build_excel(
        extracted,
        content,
        journal_type,
        week,
        load_mode=load_mode,
        parent_resource_id=parent_resource_id,
    )

    return output_path, extracted





app = FastAPI(title="Journal Generator API", version="1.0.0")



def _cors_origins() -> list[str]:

    origins = ["http://localhost:3000", "http://127.0.0.1:3000"]

    extra = os.environ.get("CORS_ORIGINS", "").strip()

    if extra:

        origins.extend(o.strip() for o in extra.split(",") if o.strip())

    public = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "").strip()

    if public:

        origins.append(f"https://{public.removeprefix('https://').removeprefix('http://')}")

    return list(dict.fromkeys(origins))



app.add_middleware(

    CORSMiddleware,

    allow_origins=_cors_origins(),

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"],

)





@app.get("/health")

def health():

    return {

        "status": "ok",

        "message": "Journal Generator API is running",

        "google_sheets": google_sheets_configured(),

    }





@app.post("/generate")

async def generate(

    syllabus: UploadFile = File(...),

    week: int = Form(...),

    journal_type: str = Form(...),  # "RJ" or "RLJ"

    output_format: str = Form("google"),  # "google" or "excel"

    template_doc_url: str = Form(""),

    sample_solution_url: str = Form(""),

    load_mode: str = Form("new_topic"),

    parent_resource_id: str = Form(""),

):

    if week < 1 or week > 10:

        raise HTTPException(status_code=400, detail="Week must be between 1 and 10")

    if journal_type not in ("RJ", "RLJ"):

        raise HTTPException(status_code=400, detail="journal_type must be 'RJ' or 'RLJ'")

    if output_format not in ("google", "excel"):

        raise HTTPException(status_code=400, detail="output_format must be 'google' or 'excel'")

    if not is_syllabus_file(syllabus.filename):

        raise HTTPException(status_code=400, detail="Syllabus must be .docx or .pdf")



    try:

        file_bytes = await syllabus.read()

        syllabus_text = parse_syllabus(syllabus.filename, file_bytes)

        _require_course_module(syllabus_text)

        load_mode, parent_id = _parse_load_target(load_mode, parent_resource_id)



        output, extracted = _generate_week_file(

            syllabus_text,
            week,
            journal_type,
            output_format,
            template_doc_url=template_doc_url.strip() or None,
            sample_solution_url=sample_solution_url.strip() or None,
            load_mode=load_mode,
            parent_resource_id=parent_id,

        )



        if output_format == "google":

            return JSONResponse(content=output)



        subject_slug = extracted["subject_name"].replace(" ", "_")[:30]

        filename = f"{subject_slug}_Week{week}_{journal_type}.xlsx"



        return FileResponse(

            path=output,

            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",

            filename=filename,

        )



    except HTTPException:

        raise

    except ValueError as e:

        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:

        traceback.print_exc()

        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")




@app.post("/generate-assignments")

async def generate_assignments(

    syllabus: Optional[UploadFile] = File(None),

    module_weeks: str = Form(...),

    assignments: str = Form(...),

    output_format: str = Form("google"),

    template_doc_url: str = Form(""),

    sample_solution_url: str = Form(""),

    module_files: List[UploadFile] = File(...),

    questions_doc: UploadFile = File(...),

    answers_doc: UploadFile = File(...),

    load_mode: str = Form("new_topic"),

    parent_resource_id: str = Form(""),

):

    if output_format not in ("google", "excel"):

        raise HTTPException(status_code=400, detail="output_format must be 'google' or 'excel'")

    try:

        assignment_numbers = sorted(

            {int(x.strip()) for x in assignments.split(",") if x.strip()}

        )

    except ValueError:

        raise HTTPException(

            status_code=400,

            detail="assignments must be comma-separated numbers 1-5 (e.g. 1,2,3)",

        )

    if not assignment_numbers or any(n < 1 or n > 5 for n in assignment_numbers):

        raise HTTPException(

            status_code=400,

            detail="Select assignment numbers between 1 and 5",

        )

    if not is_syllabus_file(questions_doc.filename) or not is_syllabus_file(answers_doc.filename):

        raise HTTPException(

            status_code=400,

            detail="Questions and answers must be .docx or .pdf",

        )

    if not module_files:

        raise HTTPException(status_code=400, detail="Upload at least one module file")

    try:

        week_list = [int(x.strip()) for x in module_weeks.split(",") if x.strip()]

    except ValueError:

        raise HTTPException(status_code=400, detail="module_weeks must be comma-separated numbers")

    if len(week_list) != len(module_files):

        raise HTTPException(

            status_code=400,

            detail="Number of module files must match module_weeks list",

        )

    needed_weeks = required_module_weeks(assignment_numbers)

    if sorted(set(week_list)) != needed_weeks:

        raise HTTPException(

            status_code=400,

            detail=f"Upload one file per module week: {needed_weeks}",

        )

    try:

        module_texts: dict[int, str] = {}

        for week, f in zip(week_list, module_files):

            if not is_syllabus_file(f.filename):

                raise HTTPException(

                    status_code=400,

                    detail=f"Module file for week {week} must be .docx or .pdf",

                )

            text = parse_syllabus(f.filename, await f.read())

            if len(text) < 50:

                raise HTTPException(

                    status_code=400,

                    detail=f"Module week {week} file appears empty",

                )

            try:

                ensure_course_syllabus(text)

            except ValueError as e:

                raise HTTPException(

                    status_code=400,

                    detail=f"Module week {week}: {e}",

                )

            module_texts[week] = text

        syllabus_text = None
        course_subject = None
        all_module_names = None

        if syllabus and syllabus.filename and is_syllabus_file(syllabus.filename):
            syllabus_text = parse_syllabus(syllabus.filename, await syllabus.read())
            _require_course_module(syllabus_text)
            course_subject = extract_course_subject(syllabus_text)
            all_module_names = list_syllabus_module_names(syllabus_text)
        else:
            course_subject, all_module_names = derive_course_context_from_module_texts(
                module_texts
            )

        questions_text = parse_syllabus(questions_doc.filename, await questions_doc.read())

        answers_text = parse_syllabus(answers_doc.filename, await answers_doc.read())

        if len(questions_text) < 50:

            raise HTTPException(status_code=400, detail="Questions document appears empty")

        if len(answers_text) < 50:

            raise HTTPException(status_code=400, detail="Answers document appears empty")

        parsed_docs = parse_assignment_documents(

            questions_text, answers_text, assignment_numbers

        )

        assignment_items = []

        subject_name = None

        for n in assignment_numbers:

            extracted = extract_assignment_modules(
                module_texts,
                n,
                syllabus_text=syllabus_text,
                course_subject=course_subject,
                all_module_names=all_module_names,
            )

            subject_name = extracted.get("course_subject") or extracted["subject_name"]

            content = generate_assignment_content(

                extracted,

                parsed_docs[n],

                template_doc_url=template_doc_url.strip() or None,

                sample_solution_url=sample_solution_url.strip() or None,

            )

            validate_assignment_content(content)

            assignment_items.append((extracted, content))

        load_mode, parent_id = _parse_load_target(load_mode, parent_resource_id)

        if output_format == "google":

            result = build_assignments_google_sheet(
                assignment_items,
                subject_name,
                load_mode=load_mode,
                parent_resource_id=parent_id,
            )

            return JSONResponse(content=result)

        output_path, _ = build_assignments_excel(
            assignment_items,
            subject_name,
            load_mode=load_mode,
            parent_resource_id=parent_id,
        )

        subject_slug = subject_name.replace(" ", "_")[:30]

        nums = "_".join(str(n) for n in assignment_numbers)

        filename = f"{subject_slug}_Assignments_{nums}.xlsx"

        return FileResponse(

            path=output_path,

            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",

            filename=filename,

        )

    except HTTPException:

        raise

    except ValueError as e:

        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:

        traceback.print_exc()

        raise HTTPException(status_code=500, detail=f"Assignment generation failed: {str(e)}")




class LoadToPortalRequest(BaseModel):
    spread_sheet_name: str
    resource_ids: list[str]


@app.post("/load-to-portal")
async def load_to_portal(body: LoadToPortalRequest):
    name = body.spread_sheet_name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="spread_sheet_name is required")
    resource_ids = [rid.strip() for rid in body.resource_ids if rid.strip()]
    if not resource_ids:
        raise HTTPException(status_code=400, detail="resource_ids is required for unlock step")

    try:
        from portal_loader import load_sheet_to_portal

        result = await asyncio.to_thread(load_sheet_to_portal, name, resource_ids)
        return JSONResponse(content=result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Portal load failed: {str(e)}")




@app.post("/subject-type")

async def subject_type(

    syllabus: UploadFile = File(...),

):

    if not is_syllabus_file(syllabus.filename):
        raise HTTPException(
            status_code=400,
            detail="This file is not a syllabus. Upload a course module as .docx or .pdf only.",
        )

    file_bytes = await syllabus.read()
    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="This file is empty. Upload a course syllabus with module content.",
        )
    try:
        syllabus_text = parse_syllabus(syllabus.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="This file could not be read as a syllabus. Upload a valid .docx or .pdf.",
        )

    if len(syllabus_text) < 100:
        raise HTTPException(
            status_code=400,
            detail="This file has no readable syllabus text. Upload a course syllabus with module content.",
        )
    try:
        ensure_course_syllabus(syllabus_text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"has_lab": _detect_lab(syllabus_text)}





@app.post("/generate-all")

async def generate_all(

    syllabus: UploadFile = File(...),

    output_format: str = Form("excel"),

):

    if not is_syllabus_file(syllabus.filename):

        raise HTTPException(status_code=400, detail="Syllabus must be .docx or .pdf")



    try:

        file_bytes = await syllabus.read()

        syllabus_text = parse_syllabus(syllabus.filename, file_bytes)

        _require_course_module(syllabus_text)

        has_lab = _detect_lab(syllabus_text)



        if output_format == "google":

            sheet_links = []

            errors = []

            subject_slug = "course"



            for week in range(1, 11):

                try:

                    result, extracted = _generate_week_file(

                        syllabus_text, week, "RJ", "google"

                    )

                    subject_slug = extracted["subject_name"].replace(" ", "_")[:30]

                    sheet_links.append({"week": week, "type": "RJ", **result})



                    if has_lab:

                        rlj_result, _ = _generate_week_file(

                            syllabus_text, week, "RLJ", "google"

                        )

                        sheet_links.append({"week": week, "type": "RLJ", **rlj_result})

                except Exception as e:

                    errors.append(f"Week {week}: {str(e)}")



            if not sheet_links:

                raise HTTPException(

                    status_code=500,

                    detail="Generation failed for all weeks. " + "; ".join(errors),

                )



            return JSONResponse(

                content={

                    "subject": subject_slug,

                    "sheets": sheet_links,

                    "errors": errors,

                }

            )



        generated_files: list[tuple[str, str]] = []

        errors: list[str] = []

        subject_slug = "course"



        for week in range(1, 11):

            try:

                output_path, extracted = _generate_week_file(

                    syllabus_text, week, "RJ", "excel"

                )

                subject_slug = extracted["subject_name"].replace(" ", "_")[:30]

                generated_files.append((f"Week{week}_RJ.xlsx", output_path))



                if has_lab:

                    rlj_path, _ = _generate_week_file(

                        syllabus_text, week, "RLJ", "excel"

                    )

                    generated_files.append((f"Week{week}_RLJ.xlsx", rlj_path))

            except Exception as e:

                errors.append(f"Week {week}: {str(e)}")



        if not generated_files:

            raise HTTPException(

                status_code=500,

                detail="Generation failed for all weeks. " + "; ".join(errors),

            )



        output_dir = os.path.join(os.path.expanduser("~"), "Desktop", "journal_outputs")

        os.makedirs(output_dir, exist_ok=True)

        zip_filename = f"{subject_slug}_AllWeeks_{uuid.uuid4().hex[:6]}.zip"

        zip_path = os.path.join(output_dir, zip_filename)



        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:

            for arcname, fpath in generated_files:

                zf.write(fpath, arcname)

            if errors:

                report = "Validation / generation errors:\n" + "\n".join(errors)

                zf.writestr("_generation_report.txt", report)



        download_name = f"{subject_slug}_AllWeeks.zip"

        return FileResponse(

            path=zip_path,

            media_type="application/zip",

            filename=download_name,

        )



    except HTTPException:

        raise

    except ValueError as e:

        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:

        traceback.print_exc()

        raise HTTPException(status_code=500, detail=f"Bulk generation failed: {str(e)}")





@app.post("/extract-only")

async def extract_only(

    syllabus: UploadFile = File(...),

    week: int = Form(...),

):

    if not is_syllabus_file(syllabus.filename):

        raise HTTPException(status_code=400, detail="Syllabus must be .docx or .pdf")



    file_bytes = await syllabus.read()

    syllabus_text = parse_syllabus(syllabus.filename, file_bytes)

    _require_course_module(syllabus_text)

    extracted = extract_module_data(syllabus_text, week)

    return extracted



FRONTEND_BUILD_DIR = os.environ.get(

    "FRONTEND_BUILD_DIR",

    os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend_build"),

)



if os.path.isdir(FRONTEND_BUILD_DIR):

    _static_assets = os.path.join(FRONTEND_BUILD_DIR, "static")

    if os.path.isdir(_static_assets):

        app.mount("/static", StaticFiles(directory=_static_assets), name="frontend-static")



    @app.get("/{full_path:path}")

    async def serve_frontend(full_path: str):

        candidate = os.path.normpath(os.path.join(FRONTEND_BUILD_DIR, full_path))

        if (

            full_path

            and candidate.startswith(os.path.normpath(FRONTEND_BUILD_DIR))

            and os.path.isfile(candidate)

        ):

            return FileResponse(candidate)

        return FileResponse(os.path.join(FRONTEND_BUILD_DIR, "index.html"))


