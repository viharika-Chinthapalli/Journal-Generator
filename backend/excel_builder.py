import uuid
import shutil
import os
from openpyxl import load_workbook

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RJ_TEMPLATE_PATH  = os.path.join(BASE_DIR, "rj_template.xlsx")
RLJ_TEMPLATE_PATH = os.path.join(BASE_DIR, "rlj_template.xlsx")


def _new_uuid():
    return str(uuid.uuid4())


def build_excel(extracted: dict, content: dict, journal_type: str, week: int) -> str:
    """
    Load correct template (RJ or RLJ), regenerate ALL UUIDs (matched across sheets),
    update week-specific names, update content — preserve ALL original cell formatting.
    """
    template_path = RJ_TEMPLATE_PATH if journal_type == "RJ" else RLJ_TEMPLATE_PATH

    output_dir = os.path.join(os.path.expanduser("~"), "Desktop", "journal_outputs")
    os.makedirs(output_dir, exist_ok=True)

    subject_slug = extracted["subject_name"].replace(" ", "_")[:20]
    filename = f"{subject_slug}_Week{week}_{journal_type}_{uuid.uuid4().hex[:6]}.xlsx"
    output_path = os.path.join(output_dir, filename)

    # Copy template first — this preserves ALL formatting
    shutil.copy(template_path, output_path)

    wb = load_workbook(output_path)

    # ─── Generate fresh UUIDs for this document ───────────────────────────────
    # These UUIDs must match across sheets — generate once, pass everywhere
    ids = {
        "course_id":            _new_uuid(),   # Courses.course_id  <->  ResourceSchedule.resource_id
        "unit_id":              _new_uuid(),   # Units.unit_id  <->  Projects.project_id  <->  ProjectAIEvaluation.project_id  <->  ResourcesData.resource_id
        "common_unit_id":       _new_uuid(),   # Units.common_unit_id
        "learning_resource_id": _new_uuid(),   # ProjectLearningResources.learning_resource_uuid  <->  Projects.learning_resource_id
        "prompt_id":            _new_uuid(),   # ProjectPromptConfig.prompt_id  <->  ProjectAIEvaluation.prompt_config_id
        "topic_id":             _new_uuid(),   # Topics.topic_id
    }

    journal_label = "Reflective Journal" if journal_type == "RJ" else "Reflective Lab Journal"

    _update_resources_data(wb, ids)
    _update_resource_schedule(wb, ids)
    _update_topics(wb, ids, week)
    _update_courses(wb, ids, extracted, journal_label)
    _update_units(wb, ids)
    _update_projects(wb, ids, week, journal_type)
    _update_project_prompt_config(wb, ids, content, journal_type, week)
    _update_project_learning_resources(wb, ids, content, journal_type, week)
    _update_project_ai_evaluation(wb, ids, content)

    wb.save(output_path)
    return output_path


# ─────────────────────────────────────────────────────────────────────────────
# Sheet updaters
# ─────────────────────────────────────────────────────────────────────────────

def _update_resources_data(wb, ids):
    """ResourcesData: resource_id (row2) = unit_id; parent_resources (row3) = course_id"""
    if "ResourcesData" not in wb.sheetnames:
        return
    ws = wb["ResourcesData"]
    ws.cell(2, 1).value = ids["unit_id"]
    ws.cell(3, 8).value = ids["course_id"]


def _update_resource_schedule(wb, ids):
    """ResourceSchedule: resource_id = course_id"""
    if "ResourceSchedule" not in wb.sheetnames:
        return
    ws = wb["ResourceSchedule"]
    ws.cell(2, 1).value = ids["course_id"]


def _update_topics(wb, ids, week):
    """Topics: topic_id = new uuid; title = Week - {week}"""
    if "Topics" not in wb.sheetnames:
        return
    ws = wb["Topics"]
    ws.cell(2, 1).value = ids["topic_id"]
    ws.cell(2, 2).value = f"Week - {week}"


def _update_courses(wb, ids, extracted, journal_label):
    """Courses: course_id = new uuid; title = subject; description updated"""
    if "Courses" not in wb.sheetnames:
        return
    ws = wb["Courses"]
    ws.cell(2, 1).value = ids["course_id"]
    ws.cell(2, 2).value = extracted["subject_name"]
    ws.cell(2, 3).value = (
        f"{extracted['module_number']}: {extracted['module_name']} - {journal_label}"
    )


def _update_units(wb, ids):
    """Units: unit_id = new uuid; common_unit_id = new uuid"""
    if "Units" not in wb.sheetnames:
        return
    ws = wb["Units"]
    ws.cell(2, 1).value = ids["unit_id"]
    ws.cell(2, 2).value = ids["common_unit_id"]


def _update_projects(wb, ids, week, journal_type):
    """
    Projects:
      project_id           = unit_id          (matches Units + ResourcesData + ProjectAIEvaluation)
      name                 = 'Reflective Journal - {week}' or 'Reflective Lab Journal - {week}'
      learning_resource_id = learning_resource_id (matches ProjectLearningResources)
    """
    if "Projects" not in wb.sheetnames:
        return
    ws = wb["Projects"]
    ws.cell(2, 1).value = ids["unit_id"]
    if journal_type == "RJ":
        ws.cell(2, 2).value = f"Reflective Journal - {week}"
    else:
        ws.cell(2, 2).value = f"Reflective Lab Journal - {week}"
    ws.cell(2, 3).value = ids["learning_resource_id"]


def _update_project_prompt_config(wb, ids, content, journal_type, week):
    """
    ProjectPromptConfig:
      prompt_id  = new uuid  (matches ProjectAIEvaluation.prompt_config_id)
      name_enum  = 'Project - {week}'
      prompt     = generated prompt text
    """
    if "ProjectPromptConfig" not in wb.sheetnames:
        return
    ws = wb["ProjectPromptConfig"]
    ws.cell(2, 1).value = ids["prompt_id"]
    ws.cell(2, 2).value = f"Project - {week}"
    ws.cell(2, 3).value = content["rj_prompt"] if journal_type == "RJ" else content["rlj_prompt"]


def _update_project_learning_resources(wb, ids, content, journal_type, week):
    """
    ProjectLearningResources:
      learning_resource_uuid = learning_resource_id  (matches Projects.learning_resource_id)
      Title                  = 'MODULE - {week}'
      Content                = generated markdown content
    """
    if "ProjectLearningResources" not in wb.sheetnames:
        return
    ws = wb["ProjectLearningResources"]
    ws.cell(2, 1).value = ids["learning_resource_id"]
    ws.cell(2, 2).value = f"MODULE - {week}"
    ws.cell(2, 3).value = content["rj_content"] if journal_type == "RJ" else content["rlj_content"]


def _update_project_ai_evaluation(wb, ids, content):
    """
    ProjectAIEvaluation:
      project_id       = unit_id    (matches Projects.project_id + Units.unit_id)
      answer           = model answer
      prompt_config_id = prompt_id  (matches ProjectPromptConfig.prompt_id)
    """
    if "ProjectAIEvaluation" not in wb.sheetnames:
        return
    ws = wb["ProjectAIEvaluation"]
    ws.cell(2, 1).value = ids["unit_id"]
    ws.cell(2, 2).value = content["model_answer"]
    ws.cell(2, 3).value = ids["prompt_id"]