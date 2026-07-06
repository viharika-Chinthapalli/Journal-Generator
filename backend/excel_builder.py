import uuid
import shutil
import os
from openpyxl import load_workbook

from sheet_data import new_ids, build_cell_updates, build_multi_assignment_updates, apply_updates_to_workbook

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RJ_TEMPLATE_PATH = os.path.join(BASE_DIR, "rj_template.xlsx")
RLJ_TEMPLATE_PATH = os.path.join(BASE_DIR, "rlj_template.xlsx")


def build_excel(
    extracted: dict,
    content: dict,
    journal_type: str,
    week: int,
    load_mode: str = "new_topic",
    parent_resource_id: str | None = None,
) -> tuple[str, list[str]]:
    """
    Load correct template (RJ or RLJ), regenerate ALL UUIDs (matched across sheets),
    update week-specific names, update content — reset font/color on filled cells.
    Returns (output_path, resource_ids) where resource_ids are unit IDs for portal unlock.
    """
    template_path = RJ_TEMPLATE_PATH if journal_type == "RJ" else RLJ_TEMPLATE_PATH

    output_dir = os.path.join(os.path.expanduser("~"), "Desktop", "journal_outputs")
    os.makedirs(output_dir, exist_ok=True)

    subject_slug = extracted["subject_name"].replace(" ", "_")[:20]
    filename = f"{subject_slug}_Week{week}_{journal_type}_{uuid.uuid4().hex[:6]}.xlsx"
    output_path = os.path.join(output_dir, filename)

    shutil.copy(template_path, output_path)
    wb = load_workbook(output_path)

    ids = new_ids()
    updates = build_cell_updates(
        ids,
        extracted,
        content,
        journal_type,
        week,
        load_mode=load_mode,
        parent_resource_id=parent_resource_id,
    )
    apply_updates_to_workbook(wb, updates)

    wb.save(output_path)
    return output_path, [ids["unit_id"]]


def build_assignments_excel(
    assignment_items: list[tuple[dict, dict]],
    subject_name: str,
    load_mode: str = "new_topic",
    parent_resource_id: str | None = None,
) -> tuple[str, list[str]]:
    """
    assignment_items: list of (extracted, content) per assignment number.
    Uses RJ template layout with one row per assignment.
    """
    template_path = RJ_TEMPLATE_PATH
    output_dir = os.path.join(os.path.expanduser("~"), "Desktop", "journal_outputs")
    os.makedirs(output_dir, exist_ok=True)

    subject_slug = subject_name.replace(" ", "_")[:20]
    nums = "_".join(str(e["assignment_number"]) for e, _ in assignment_items)
    filename = f"{subject_slug}_Assignments_{nums}_{uuid.uuid4().hex[:6]}.xlsx"
    output_path = os.path.join(output_dir, filename)

    shutil.copy(template_path, output_path)
    wb = load_workbook(output_path)

    rows_data = []
    for extracted, content in assignment_items:
        ids = new_ids()
        rows_data.append((ids, extracted, content))

    updates = build_multi_assignment_updates(
        rows_data,
        load_mode=load_mode,
        parent_resource_id=parent_resource_id,
    )
    apply_updates_to_workbook(wb, updates)
    wb.save(output_path)
    resource_ids = [ids["unit_id"] for ids, _, _ in rows_data]
    return output_path, resource_ids
