
# SecurePay Sentinel
# Login Processor

from modules.behaviour_analyzer import analyze_login
from modules.risk_calculator import calculate_risk_score
from modules.severity_classifier import classify_severity
from modules.customer_manager import (
    get_customer,
    normalize_customer_id,
    update_customer_after_login
)
from utils.file_handler import (
    load_json_list,
    has_record_id,
    find_duplicate_ids,
    write_json
)


LOGIN_FILE = "login_attempts.json"


# Check if a login ID already exists in stored records
def is_duplicate_login(login_id):
    """Check for duplicate login IDs in login_attempts.json."""

    logins, is_corrupted = load_json_list(LOGIN_FILE)

    if is_corrupted or logins is None:
        return False

    return has_record_id(logins, "login_id", login_id)


# Find any duplicate login IDs already present in stored records
def find_duplicate_logins():
    """Return duplicate login IDs found in login_attempts.json."""

    logins, is_corrupted = load_json_list(LOGIN_FILE)

    if is_corrupted or logins is None:
        return []

    return find_duplicate_ids(logins, "login_id")


def _build_rejected_result(login_id, customer_id, location, device,
                           login_hour, status, severity, message):
    """Build a standardized error or rejection result dictionary."""

    return {
        "login_id": login_id,
        "customer_id": customer_id,
        "location": location,
        "device": device,
        "login_hour": login_hour,
        "risk_score": 0,
        "severity": severity,
        "status": status,
        "reasons": [],
        "message": message
    }


def _validate_and_normalize_login(login_attempt):
    """
    Validate required login fields and normalize text inputs.
    Returns (normalized_login, error_message).
    """

    if not isinstance(login_attempt, dict):
        return None, "Login attempt data must be a dictionary."

    raw_login_id = login_attempt.get("login_id")
    raw_cust_id = login_attempt.get("customer_id")
    raw_location = login_attempt.get("location")
    raw_device = login_attempt.get("device")
    raw_hour = login_attempt.get("login_hour")

    login_id = (
        str(raw_login_id).strip() if raw_login_id is not None else ""
    )
    if not login_id:
        return None, "Login ID cannot be empty."

    customer_id = normalize_customer_id(raw_cust_id)
    if not customer_id:
        return None, "Customer ID cannot be empty."

    location = (
        str(raw_location).strip().title()
        if raw_location is not None else ""
    )
    if not location:
        return None, "Login location cannot be empty."

    device = (
        str(raw_device).strip().title()
        if raw_device is not None else ""
    )
    if not device:
        return None, "Device name cannot be empty."

    # Validate login_hour as an integer between 0 and 23 (reject bool/float)
    if isinstance(raw_hour, (bool, float)) or raw_hour is None:
        return None, "Invalid login hour. Must be an integer between 0 and 23."

    if isinstance(raw_hour, str):
        stripped_hour = raw_hour.strip()
        try:
            login_hour = int(stripped_hour)
        except ValueError:
            return None, "Invalid login hour. Must be an integer between 0 and 23."
    elif isinstance(raw_hour, int):
        login_hour = raw_hour
    else:
        return None, "Invalid login hour. Must be an integer between 0 and 23."

    if login_hour < 0 or login_hour > 23:
        return None, "Login hour must be between 0 and 23."

    return {
        "login_id": login_id,
        "customer_id": customer_id,
        "location": location,
        "device": device,
        "login_hour": login_hour
    }, None


def process_login(login_attempt):
    """
    Process a single login attempt through the full pipeline:
    1. Validate and normalize input fields.
    2. Load stored login attempts safely and check for duplicates.
    3. Validate customer exists.
    4. Analyze login behaviour (location, device, hour).
    5. Calculate risk score.
    6. Classify severity.
    7. Store the result.
    8. Update customer profile (without trusting suspicious attributes).
    """

    # Step 1: Validate and normalize inputs
    normalized_login, error_message = _validate_and_normalize_login(
        login_attempt
    )

    if error_message:
        raw = login_attempt if isinstance(login_attempt, dict) else {}
        return _build_rejected_result(
            str(raw.get("login_id", "")).strip(),
            normalize_customer_id(raw.get("customer_id", "")),
            str(raw.get("location", "")).strip(),
            str(raw.get("device", "")).strip(),
            raw.get("login_hour", ""),
            status="INVALID_INPUT",
            severity="N/A",
            message=error_message
        )

    login_id = normalized_login["login_id"]
    customer_id = normalized_login["customer_id"]

    # Step 2: Load stored logins and check for duplicate ID
    logins, is_corrupted = load_json_list(LOGIN_FILE)

    if is_corrupted:
        return _build_rejected_result(
            login_id,
            customer_id,
            normalized_login["location"],
            normalized_login["device"],
            normalized_login["login_hour"],
            status="STORAGE_ERROR",
            severity="N/A",
            message=(
                "Login attempts file is corrupted or unreadable. "
                "Processing aborted to protect existing data."
            )
        )

    if has_record_id(logins, "login_id", login_id):
        return _build_rejected_result(
            login_id,
            customer_id,
            normalized_login["location"],
            normalized_login["device"],
            normalized_login["login_hour"],
            status="DUPLICATE_REJECTED",
            severity="N/A",
            message="Login attempt rejected: duplicate login ID."
        )

    # Step 3: Validate customer exists
    profile = get_customer(customer_id)

    if profile is None:
        return _build_rejected_result(
            login_id,
            customer_id,
            normalized_login["location"],
            normalized_login["device"],
            normalized_login["login_hour"],
            status="UNKNOWN_CUSTOMER",
            severity="UNASSESSED",
            message="Login attempt rejected: customer not found."
        )

    # Step 4: Analyze login behaviour
    analysis_result = analyze_login(
        customer_id,
        normalized_login
    )

    # Step 5: Calculate risk score
    risk_result = calculate_risk_score(analysis_result)

    # Step 6: Classify severity
    severity_result = classify_severity(risk_result)

    # Step 7: Prepare final result
    final_result = {
        "login_id": login_id,
        "customer_id": customer_id,
        "location": normalized_login["location"],
        "device": normalized_login["device"],
        "login_hour": normalized_login["login_hour"],
        "risk_score": severity_result["risk_score"],
        "severity": severity_result["severity"],
        "status": severity_result["status"],
        "reasons": risk_result["reasons"],
        "activity_type": "LOGIN"
    }

    # Step 8: Store login result
    logins.append(final_result)

    if not write_json(LOGIN_FILE, logins):
        print("Warning: Login result could not be saved.")

    # Step 9: Update customer profile
    suspicious_types = [
        a["type"] for a in analysis_result.get(
            "unusual_activities", []
        )
    ]

    is_suspicious_location = "UNUSUAL_LOCATION" in suspicious_types
    is_suspicious_device = "UNKNOWN_DEVICE" in suspicious_types
    is_suspicious_hour = "UNUSUAL_LOGIN_TIME" in suspicious_types

    update_customer_after_login(
        customer_id,
        normalized_login,
        is_suspicious_location=is_suspicious_location,
        is_suspicious_device=is_suspicious_device,
        is_suspicious_hour=is_suspicious_hour
    )

    return final_result
