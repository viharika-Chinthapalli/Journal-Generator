"""Validate extracted syllabus data and generated journal content before Excel export."""


def validate_extracted(extracted: dict, week: int) -> None:
    required = [
        "subject_name",
        "module_number",
        "module_name",
        "topics",
        "lab_title",
        "lab_description",
        "scope_keywords",
    ]
    for key in required:
        if key not in extracted or extracted[key] in (None, "", []):
            raise ValueError(f"Week {week}: missing or empty '{key}'")

    if not isinstance(extracted["topics"], list) or len(extracted["topics"]) < 1:
        raise ValueError(f"Week {week}: topics must be a non-empty list")

    if not isinstance(extracted["scope_keywords"], list) or len(extracted["scope_keywords"]) < 3:
        raise ValueError(f"Week {week}: scope_keywords must have at least 3 entries")

    if len(str(extracted["subject_name"]).strip()) < 2:
        raise ValueError(f"Week {week}: subject_name is too short")


def validate_content(content: dict, journal_type: str) -> None:
    for key in ("model_answer", "rj_prompt", "rlj_prompt", "rj_content", "rlj_content"):
        if key not in content or not str(content[key]).strip():
            raise ValueError(f"Missing or empty generated content field '{key}'")

    prompt_key = "rj_prompt" if journal_type == "RJ" else "rlj_prompt"
    if len(content[prompt_key]) < 50:
        raise ValueError(f"{journal_type} evaluation prompt is too short")

    if len(content["model_answer"]) < 100:
        raise ValueError("Model answer is too short — generation may have failed")


def validate_assignment_content(content: dict) -> None:
    for key in ("prompt", "lr_content", "model_answer", "questions", "reference_answers"):
        if key not in content or not str(content[key]).strip():
            raise ValueError(f"Missing or empty assignment field '{key}'")
    if len(content["prompt"]) < 50:
        raise ValueError("Assignment evaluation prompt is too short")
    if len(content["model_answer"]) < 50:
        raise ValueError("Assignment model answer is too short")
