"""Load a generated Google Sheet into the NKB learning portal via Django admin."""

import json
import os
import time

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

DATA_SETS_TO_LOAD = [
    "ResourcesData",
    "Units",
    "Projects",
    "ProjectPromptConfig",
    "ProjectLearningResources",
    "ProjectAIEvaluation",
]

WAIT_TIME = int(os.environ.get("PORTAL_SELENIUM_WAIT", "20"))
POLL_INTERVAL_SEC = int(os.environ.get("PORTAL_STATUS_POLL_SEC", "2"))
SUCCESS_TIMEOUT_SEC = int(os.environ.get("PORTAL_SUCCESS_TIMEOUT", "600"))
SUBMIT_ACK_SEC = int(os.environ.get("PORTAL_SUBMIT_ACK_SEC", "30"))
CONTENT_LOADING_ADD_URL = os.environ.get(
    "PORTAL_CONTENT_LOADING_URL",
    "https://nkb-backend-ccbp-beta.earlywave.in/admin/nkb_load_data/contentloading/add/",
).strip()

SUCCESS_XPATH = "//div[contains(@class,'readonly') and normalize-space(text())='SUCCESS']"
FAILURE_XPATH = "//div[contains(@class,'readonly') and normalize-space(text())='FAILURE']"
CONTINUE_BUTTON_XPATH = (
    "//input[@type='submit' and @name='_continue' and @value='Save and continue editing']"
)
ADD_FORM_PATH = "/contentloading/add/"


def _portal_config() -> tuple[str, str, str]:
    username = os.environ.get("PORTAL_ADMIN_USERNAME", "").strip()
    password = os.environ.get("PORTAL_ADMIN_PASSWORD", "").strip()
    if not username or not password:
        raise ValueError(
            "PORTAL_ADMIN_USERNAME and PORTAL_ADMIN_PASSWORD must be set in .env"
        )
    return CONTENT_LOADING_ADD_URL, username, password


def _build_sheet_loading_json(spread_sheet_name: str) -> str:
    payload = {
        "spread_sheet_name": spread_sheet_name,
        "data_sets_to_be_loaded": DATA_SETS_TO_LOAD,
    }
    return json.dumps(payload, indent=2)


def _build_unlock_json(resource_ids: list[str]) -> str:
    payload = {"resource_ids": resource_ids}
    return json.dumps(payload, indent=4)


def _login_if_needed(driver, wait, username: str, password: str) -> None:
    """Django redirects to login when opening the add URL while logged out."""
    try:
        short_wait = WebDriverWait(driver, 4)
        user_field = short_wait.until(
            EC.presence_of_element_located((By.ID, "id_username"))
        )
        user_field.clear()
        user_field.send_keys(username)
        pass_field = driver.find_element(By.ID, "id_password")
        pass_field.clear()
        pass_field.send_keys(password)
        driver.find_element(By.XPATH, "//input[@type='submit']").click()
        wait.until(EC.presence_of_element_located((By.ID, "id_input_data")))
    except TimeoutException:
        pass


def _set_textarea_value(driver, element, text: str) -> None:
    """Set full textarea content at once — send_keys() truncates long JSON."""
    driver.execute_script(
        """
        const el = arguments[0];
        const val = arguments[1];
        el.focus();
        el.value = val;
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        """,
        element,
        text,
    )
    written = element.get_attribute("value") or ""
    if len(written) < max(len(text) - 2, int(len(text) * 0.98)):
        raise ValueError(
            f"Textarea incomplete after fill ({len(written)} chars, expected {len(text)})"
        )


def _is_add_form_page(driver) -> bool:
    return ADD_FORM_PATH in driver.current_url


def _is_change_form_page(driver) -> bool:
    return "/contentloading/" in driver.current_url and "/change/" in driver.current_url


def _portal_load_status(driver) -> str | None:
    """Return SUCCESS, FAILURE, or None while still in progress."""
    if driver.find_elements(By.XPATH, SUCCESS_XPATH):
        return "SUCCESS"
    if driver.find_elements(By.XPATH, FAILURE_XPATH):
        return "FAILURE"
    return None


def _click_save_and_continue(driver, wait) -> None:
    """Click Save and continue editing. No refresh before this."""
    btn = wait.until(EC.element_to_be_clickable((By.XPATH, CONTINUE_BUTTON_XPATH)))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
    time.sleep(0.25)
    driver.execute_script("arguments[0].click();", btn)


def _wait_for_portal_result(driver, wait) -> str:
    """
    Poll every 2s for SUCCESS/FAILURE.
    Never refresh while still on the add form (would wipe pasted JSON).
    Only refresh on the change page after submit.
    """
    deadline = time.time() + SUCCESS_TIMEOUT_SEC
    submit_deadline = time.time() + SUBMIT_ACK_SEC
    clicked = False
    click_retries = 0

    while time.time() < deadline:
        status = _portal_load_status(driver)
        if status in ("SUCCESS", "FAILURE"):
            return status

        on_add = _is_add_form_page(driver)

        if on_add:
            # Still on add form — do NOT refresh. Click once, then retry if needed.
            if not clicked:
                _click_save_and_continue(driver, wait)
                clicked = True
                submit_deadline = time.time() + SUBMIT_ACK_SEC
            elif time.time() > submit_deadline and click_retries < 2:
                _click_save_and_continue(driver, wait)
                click_retries += 1
                submit_deadline = time.time() + SUBMIT_ACK_SEC
            time.sleep(POLL_INTERVAL_SEC)
            continue

        # Left add form (change page) — safe to refresh while waiting for result
        time.sleep(POLL_INTERVAL_SEC)
        driver.refresh()
        time.sleep(0.5)

    raise TimeoutError(
        f"Portal did not reach SUCCESS or FAILURE within {SUCCESS_TIMEOUT_SEC} seconds"
    )


def _click_continue_and_wait(
    driver,
    wait,
    failure_message: str,
    input_field=None,
    expected_json: str | None = None,
) -> None:
    if input_field is not None and expected_json is not None:
        written = input_field.get_attribute("value") or ""
        if len(written) < max(len(expected_json) - 2, int(len(expected_json) * 0.98)):
            raise ValueError(
                "Portal form JSON missing before submit — "
                f"got {len(written)} chars, expected {len(expected_json)}"
            )

    result = _wait_for_portal_result(driver, wait)
    if result == "FAILURE":
        raise RuntimeError(failure_message)


def _submit_sheet_loading(driver, wait, spread_sheet_name: str) -> None:
    input_field = wait.until(EC.element_to_be_clickable((By.ID, "id_input_data")))
    json_text = _build_sheet_loading_json(spread_sheet_name)
    _set_textarea_value(driver, input_field, json_text)
    _click_continue_and_wait(
        driver,
        wait,
        "Portal sheet loading reported FAILURE",
        input_field=input_field,
        expected_json=json_text,
    )


def _submit_unlock_resources(driver, wait, resource_ids: list[str]) -> None:
    driver.get(CONTENT_LOADING_ADD_URL)
    wait.until(EC.presence_of_element_located((By.ID, "id_task_type")))

    task_select = Select(driver.find_element(By.ID, "id_task_type"))
    task_select.select_by_value("UNLOCK_RESOURCES_FOR_USERS")
    time.sleep(0.5)

    input_field = wait.until(EC.element_to_be_clickable((By.ID, "id_input_data")))
    json_text = _build_unlock_json(resource_ids)
    _set_textarea_value(driver, input_field, json_text)
    _click_continue_and_wait(
        driver,
        wait,
        "UNLOCK_RESOURCES_FOR_USERS reported FAILURE",
        input_field=input_field,
        expected_json=json_text,
    )


def load_sheet_to_portal(spread_sheet_name: str, resource_ids: list[str]) -> dict:
    """Sheet load → unlock resources; browser stays open until both steps finish."""
    if not spread_sheet_name.strip():
        raise ValueError("spread_sheet_name is required")
    if not resource_ids:
        raise ValueError("resource_ids is required")

    add_url, username, password = _portal_config()
    headless = os.environ.get("PORTAL_HEADLESS", "true").lower() in ("1", "true", "yes")

    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    chrome_bin = os.environ.get("CHROME_BIN") or os.environ.get("GOOGLE_CHROME_BIN")
    if chrome_bin:
        options.binary_location = chrome_bin

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, WAIT_TIME)

    try:
        driver.get(add_url)
        _login_if_needed(driver, wait, username, password)
        _submit_sheet_loading(driver, wait, spread_sheet_name)
        _submit_unlock_resources(driver, wait, resource_ids)
        return {
            "status": "ok",
            "message": (
                f"Sheet loading and resource unlock succeeded for '{spread_sheet_name}'"
            ),
            "spread_sheet_name": spread_sheet_name,
            "resource_ids": resource_ids,
            "data_sets": DATA_SETS_TO_LOAD,
        }
    except WebDriverException as exc:
        raise RuntimeError(
            f"Portal browser error: {exc}. "
            "Tip: run backend without --reload during portal load; set PORTAL_HEADLESS=false."
        ) from exc
    finally:
        try:
            driver.quit()
        except WebDriverException:
            pass
