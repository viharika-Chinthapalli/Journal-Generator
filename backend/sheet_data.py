import json
import uuid

from openpyxl.styles import Alignment, Font

PROJECT_METADATA_JSON = json.dumps({"supported_file_types": ["PDF"]})

DEFAULT_FONT = Font(
    name="Calibri",
    size=11,
    color="FF000000",
    bold=False,
    italic=False,
    charset=1,  # ANSI / Latin
)
WRAP_ALIGN = Alignment(wrap_text=True, vertical="top")
PLAIN_ALIGN = Alignment(vertical="top")

# Long-text columns — always wrap and reset font
_WRAP_COLS = {
    "ProjectLearningResources": {3},
    "ProjectPromptConfig": {3},
    "ProjectAIEvaluation": {2},
}


def new_ids() -> dict:
    return {
        "course_id": str(uuid.uuid4()),
        "unit_id": str(uuid.uuid4()),
        "common_unit_id": str(uuid.uuid4()),
        "learning_resource_id": str(uuid.uuid4()),
        "prompt_id": str(uuid.uuid4()),
        "topic_id": str(uuid.uuid4()),
    }


def _col_letter(col: int) -> str:
    """Convert 1-indexed column number to Excel/Sheets column letters."""
    result = ""
    while col > 0:
        col, rem = divmod(col - 1, 26)
        result = chr(65 + rem) + result
    return result


def cell_range(sheet_name: str, row: int, col: int) -> str:
    return f"'{sheet_name}'!{_col_letter(col)}{row}"



def build_cell_updates(
    ids: dict,
    extracted: dict,
    content: dict,
    journal_type: str,
    week: int,
    load_mode: str = "new_topic",
    parent_resource_id: str | None = None,
) -> list[tuple[str, int, int, str]]:
    """Returns list of (sheet_name, row, col, value) — same layout as excel_builder."""
    journal_label = "Reflective Journal" if journal_type == "RJ" else "Reflective Lab Journal"
    prompt_text = content["rj_prompt"] if journal_type == "RJ" else content["rlj_prompt"]
    lr_content = content["rj_content"] if journal_type == "RJ" else content["rlj_content"]
    project_name = (
        f"Reflective Journal - {week}"
        if journal_type == "RJ"
        else f"Reflective Lab Journal - {week}"
    )

    parent_ref = (parent_resource_id or "").strip()
    if parent_ref:
        if load_mode == "existing_topic":
            ids = {**ids, "topic_id": parent_ref}
        else:
            ids = {**ids, "course_id": parent_ref}
    elif load_mode == "existing_topic":
        parent_ref = ids["topic_id"]
    else:
        parent_ref = ids["course_id"]

    return [
        ("ResourcesData", 2, 1, ids["unit_id"]),
        ("ResourcesData", 2, 9, True),
        ("ResourcesData", 3, 8, parent_ref),
        ("ResourceSchedule", 2, 1, ids["course_id"]),
        ("Topics", 2, 1, ids["topic_id"]),
        ("Topics", 2, 2, f"Week - {week}"),
        ("Courses", 2, 1, ids["course_id"]),
        ("Courses", 2, 2, extracted["subject_name"]),
        (
            "Courses",
            2,
            3,
            f"{extracted['module_number']}: {extracted['module_name']} - {journal_label}",
        ),
        ("Units", 2, 1, ids["unit_id"]),
        ("Units", 2, 2, ids["common_unit_id"]),
        ("Projects", 2, 1, ids["unit_id"]),
        ("Projects", 2, 2, project_name),
        ("Projects", 2, 3, ids["learning_resource_id"]),
        ("Projects", 2, 4, PROJECT_METADATA_JSON),
        ("ProjectPromptConfig", 2, 1, ids["prompt_id"]),
        ("ProjectPromptConfig", 2, 2, f"Project - {week}"),
        ("ProjectPromptConfig", 2, 3, prompt_text),
        ("ProjectLearningResources", 2, 1, ids["learning_resource_id"]),
        ("ProjectLearningResources", 2, 2, f"MODULE - {week}"),
        ("ProjectLearningResources", 2, 3, lr_content),
        ("ProjectAIEvaluation", 2, 1, ids["unit_id"]),
        ("ProjectAIEvaluation", 2, 2, content["model_answer"]),
        ("ProjectAIEvaluation", 2, 3, ids["prompt_id"]),
    ]


def build_assignment_cell_updates(
    ids: dict,
    extracted: dict,
    content: dict,
    row: int,
) -> list[tuple[str, int, int, str]]:
    """One assignment row across all subsheets (row 2, 3, 4, …)."""
    n = extracted["assignment_number"]
    mod_a = extracted["module_a"]
    mod_b = extracted["module_b"]
    project_name = f"Assignment - {n}"
    course_title = (
        f"{mod_a['module_number']} & {mod_b['module_number']}: "
        f"{mod_a['module_name']} / {mod_b['module_name']} - Assignment"
    )

    updates = [
        ("ResourceSchedule", row, 1, ids["course_id"]),
        ("Topics", row, 1, ids["topic_id"]),
        ("Topics", row, 2, f"Assignment - {n}"),
        ("Courses", row, 1, ids["course_id"]),
        ("Courses", row, 2, extracted["subject_name"]),
        ("Courses", row, 3, course_title),
        ("Units", row, 1, ids["unit_id"]),
        ("Units", row, 2, ids["common_unit_id"]),
        ("Projects", row, 1, ids["unit_id"]),
        ("Projects", row, 2, project_name),
        ("Projects", row, 3, ids["learning_resource_id"]),
        ("Projects", row, 4, PROJECT_METADATA_JSON),
        ("ProjectPromptConfig", row, 1, ids["prompt_id"]),
        ("ProjectPromptConfig", row, 2, f"Assignment - {n}"),
        ("ProjectPromptConfig", row, 3, content["prompt"]),
        ("ProjectLearningResources", row, 1, ids["learning_resource_id"]),
        ("ProjectLearningResources", row, 2, f"ASSIGNMENT - {n}"),
        ("ProjectLearningResources", row, 3, content["lr_content"]),
        ("ProjectAIEvaluation", row, 1, ids["unit_id"]),
        ("ProjectAIEvaluation", row, 2, content["model_answer"]),
        ("ProjectAIEvaluation", row, 3, ids["prompt_id"]),
    ]
    return updates


def build_multi_assignment_updates(
    items: list[tuple[dict, dict, dict]],
    load_mode: str = "new_topic",
    parent_resource_id: str | None = None,
) -> list[tuple[str, int, int, str]]:
    """items: list of (ids, extracted, content) per assignment."""
    if not items:
        return []

    parent_ref = (parent_resource_id or "").strip()
    if load_mode == "existing_topic":
        id_key = "topic_id"
        if not parent_ref:
            parent_ref = items[0][0]["topic_id"]
    else:
        id_key = "course_id"
        if not parent_ref:
            parent_ref = items[0][0]["course_id"]

    all_updates: list[tuple[str, int, int, str]] = []
    for idx, (ids, extracted, content) in enumerate(items):
        sheet_row = 2 + idx
        resource_row = 2 + 2 * idx
        parent_row = 3 + 2 * idx

        ids = {**ids, id_key: parent_ref}
        all_updates.extend(build_assignment_cell_updates(ids, extracted, content, sheet_row))

        # ResourcesData uses two rows per unit: resource row + parent_resources row
        all_updates.extend(
            [
                ("ResourcesData", resource_row, 1, ids["unit_id"]),
                ("ResourcesData", resource_row, 2, "UNIT"),
                ("ResourcesData", resource_row, 6, 1),
                ("ResourcesData", resource_row, 9, True),
                ("ResourcesData", parent_row, 7, 2),
                ("ResourcesData", parent_row, 8, parent_ref),
                ("ResourcesData", parent_row, 10, True),
            ]
        )
    return all_updates


def apply_updates_to_workbook(wb, updates: list[tuple[str, int, int, str]]) -> None:
    for sheet_name, row, col, value in updates:
        if sheet_name not in wb.sheetnames:
            continue
        cell = wb[sheet_name].cell(row, col)
        cell.value = value
        # Template row 2 often has themed/red fonts — reset on every updated cell
        cell.font = DEFAULT_FONT
        cell.alignment = (
            WRAP_ALIGN if col in _WRAP_COLS.get(sheet_name, set()) else PLAIN_ALIGN
        )
