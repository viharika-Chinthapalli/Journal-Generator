import os

from googleapiclient.http import MediaFileUpload

from excel_builder import build_excel, build_assignments_excel
from google_drive_auth import get_drive_service, get_sheets_service
from googleapiclient.errors import HttpError

LEARNING_RESOURCE_SA = os.environ.get(
    "GOOGLE_LEARNING_RESOURCE_SA",
    "learningresource@nkblearningbackend.iam.gserviceaccount.com",
).strip()

# (sheet_name, row 0-indexed, col 0-indexed) — long text cells to normalize in Google Sheets
_FORMAT_CELLS = [
    ("ProjectLearningResources", 1, 2),  # row 2, col C — Content
    ("ProjectPromptConfig", 1, 2),     # row 2, col C — Prompt
    ("ProjectAIEvaluation", 1, 1),     # row 2, col B — Model answer
]

_TEXT_FORMAT = {
    "fontFamily": "Arial",
    "fontSize": 11,
    "foregroundColor": {"red": 0, "green": 0, "blue": 0},
}


def _fix_google_sheet_formatting(spreadsheet_id: str, content_rows: int = 1) -> None:
    """Reset font/locale after xlsx→Sheets conversion (template uses Droid Sans Mono)."""
    sheets = get_sheets_service()
    meta = sheets.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    sheet_ids = {
        s["properties"]["title"]: s["properties"]["sheetId"] for s in meta.get("sheets", [])
    }

    requests = [
        {
            "updateSpreadsheetProperties": {
                "properties": {"locale": "en_US"},
                "fields": "locale",
            }
        }
    ]

    for sheet_name, base_row, col in _FORMAT_CELLS:
        sid = sheet_ids.get(sheet_name)
        if sid is None:
            continue
        for offset in range(content_rows):
            row = base_row + offset
            requests.append(
                {
                    "repeatCell": {
                        "range": {
                            "sheetId": sid,
                            "startRowIndex": row,
                            "endRowIndex": row + 1,
                            "startColumnIndex": col,
                            "endColumnIndex": col + 1,
                        },
                        "cell": {
                            "userEnteredFormat": {
                                "textFormat": _TEXT_FORMAT,
                                "wrapStrategy": "WRAP",
                                "verticalAlignment": "TOP",
                            }
                        },
                        "fields": "userEnteredFormat(textFormat,wrapStrategy,verticalAlignment)",
                    }
                }
            )

    sheets.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={"requests": requests},
    ).execute()


def _upload_xlsx_as_google_sheet(
    drive_service,
    xlsx_path: str,
    title: str,
    output_folder_id: str,
    content_rows: int = 1,
) -> dict:
    created = (
        drive_service.files()
        .create(
            body={
                "name": title,
                "parents": [output_folder_id],
                "mimeType": "application/vnd.google-apps.spreadsheet",
            },
            media_body=MediaFileUpload(
                xlsx_path,
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                resumable=True,
            ),
            supportsAllDrives=True,
            fields="id, webViewLink",
        )
        .execute()
    )
    spreadsheet_id = created["id"]
    _fix_google_sheet_formatting(spreadsheet_id, content_rows=content_rows)
    shared = _share_with_learning_resource(drive_service, spreadsheet_id)
    url = created.get("webViewLink") or (
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit"
    )
    return {
        "spreadsheet_id": spreadsheet_id,
        "url": url,
        "title": title,
        "shared_with_learning_resource": shared,
        "learning_resource_email": LEARNING_RESOURCE_SA or None,
    }


def _output_folder_id() -> str:
    folder_id = os.environ.get("GOOGLE_OUTPUT_FOLDER_ID", "").strip()
    if not folder_id:
        raise ValueError(
            "GOOGLE_OUTPUT_FOLDER_ID is not set. Create a folder in Google Drive "
            "(e.g. Aurora) and paste its ID from the folder URL."
        )
    return folder_id


def _validate_output_folder(drive_service, folder_id: str, auth_mode: str, account_label: str) -> dict:
    try:
        meta = drive_service.files().get(
            fileId=folder_id,
            fields="id, name, driveId, mimeType",
            supportsAllDrives=True,
        ).execute()
    except Exception as e:
        raise ValueError(
            f"Cannot access folder ({folder_id}). "
            f"Sign in as {account_label} and ensure the folder exists. Details: {e}"
        ) from e

    if meta.get("mimeType") != "application/vnd.google-apps.folder":
        raise ValueError("GOOGLE_OUTPUT_FOLDER_ID must be a folder, not a file.")

    if auth_mode == "service_account" and not meta.get("driveId"):
        raise ValueError(
            f"Folder '{meta.get('name')}' is in My Drive — service accounts cannot save there.\n\n"
            "Fix (pick one):\n"
            "A) My Drive / Aurora folder → add to .env:\n"
            "     GOOGLE_USE_OAUTH=true\n"
            "   Then run: python setup_google_oauth.py\n\n"
            "B) Shared Drive → create folder in Shared drives, add service account as "
            "Content manager, update GOOGLE_OUTPUT_FOLDER_ID"
        )

    return meta


def _share_with_learning_resource(drive_service, spreadsheet_id: str) -> bool:
    """Grant Editor access to the learning-resource service account."""
    if not LEARNING_RESOURCE_SA:
        return False
    try:
        drive_service.permissions().create(
            fileId=spreadsheet_id,
            body={
                "type": "user",
                "role": "writer",
                "emailAddress": LEARNING_RESOURCE_SA,
            },
            sendNotificationEmail=False,
            supportsAllDrives=True,
        ).execute()
        return True
    except HttpError as e:
        # Already shared or permission exists
        if e.resp.status in (400, 403, 409):
            return True
        raise ValueError(
            f"Failed to share sheet with {LEARNING_RESOURCE_SA}: {e}"
        ) from e


def build_google_sheet(
    extracted: dict,
    content: dict,
    journal_type: str,
    week: int,
    load_mode: str = "new_topic",
    parent_resource_id: str | None = None,
) -> dict:
    """Build Excel locally, upload to Google Drive, convert to Google Sheets."""
    drive_service, auth_mode, account_label = get_drive_service()
    output_folder_id = _output_folder_id()
    _validate_output_folder(drive_service, output_folder_id, auth_mode, account_label)

    subject_slug = extracted["subject_name"].replace(" ", "_")[:30]
    title = f"{subject_slug}_Week{week}_{journal_type}"
    xlsx_path, resource_ids = build_excel(
        extracted,
        content,
        journal_type,
        week,
        load_mode=load_mode,
        parent_resource_id=parent_resource_id,
    )

    try:
        result = _upload_xlsx_as_google_sheet(
            drive_service, xlsx_path, title, output_folder_id, content_rows=1
        )
        result["resource_ids"] = resource_ids
        return result
    except Exception as e:
        raise ValueError(f"Failed to upload Google Sheet: {e}") from e


def build_assignments_google_sheet(
    assignment_items: list[tuple[dict, dict]],
    subject_name: str,
    load_mode: str = "new_topic",
    parent_resource_id: str | None = None,
) -> dict:
    """Build assignments Excel and upload as Google Sheet."""
    drive_service, auth_mode, account_label = get_drive_service()
    output_folder_id = _output_folder_id()
    _validate_output_folder(drive_service, output_folder_id, auth_mode, account_label)

    subject_slug = subject_name.replace(" ", "_")[:30]
    nums = "_".join(str(e["assignment_number"]) for e, _ in assignment_items)
    title = f"{subject_slug}_Assignments_{nums}"
    xlsx_path, resource_ids = build_assignments_excel(
        assignment_items,
        subject_name,
        load_mode=load_mode,
        parent_resource_id=parent_resource_id,
    )

    try:
        result = _upload_xlsx_as_google_sheet(
            drive_service,
            xlsx_path,
            title,
            output_folder_id,
            content_rows=len(assignment_items),
        )
        result["resource_ids"] = resource_ids
        return result
    except Exception as e:
        raise ValueError(f"Failed to upload assignments Google Sheet: {e}") from e


def google_sheets_configured() -> bool:
    from google_drive_auth import google_drive_configured

    return google_drive_configured()
