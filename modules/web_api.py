# SecurePay Sentinel
# Web API
#
# Thin bridge between the browser UI (app.py + static/index.html) and the
# existing SecurePay Sentinel modules. It contains no detection rules of its
# own: every check, score and profile update goes through the same modules
# used by the command-line application (main.py).

from modules.transaction_processor import (
    process_transaction,
    _validate_and_normalize_transaction,
    TRANSACTION_FILE
)
from modules.login_processor import (
    process_login,
    _validate_and_normalize_login,
    LOGIN_FILE
)
from modules.behaviour_analyzer import (
    analyze_transaction,
    analyze_login,
    MINIMUM_HISTORY_COUNT
)
from modules.risk_calculator import calculate_risk_score, RISK_WEIGHTS
from modules.severity_classifier import classify_severity
from modules.activity_ranker import rank_activities
from modules.customer_manager import (
    add_customer,
    get_all_customers,
    normalize_customer_id
)
from utils.file_handler import load_json_list, read_json


CUSTOMER_FILE = "customers.json"

KINDS = {
    "txn": {
        "file": TRANSACTION_FILE,
        "id_field": "transaction_id",
        "prefix": "TXN",
        "activity_type": "TRANSACTION"
    },
    "log": {
        "file": LOGIN_FILE,
        "id_field": "login_id",
        "prefix": "LOG",
        "activity_type": "LOGIN"
    }
}

SEVERITIES = ("LOW", "MEDIUM", "HIGH", "CRITICAL", "UNASSESSED")

# Results from the processors that mean the event was not accepted
REJECTED_STATUSES = (
    "INVALID_INPUT",
    "DUPLICATE_REJECTED",
    "UNKNOWN_CUSTOMER",
    "STORAGE_ERROR"
)


class ApiError(Exception):
    """An error to show to the user, with the HTTP status code to send."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def _kind(kind):
    if kind not in KINDS:
        raise ApiError("Unknown activity type.")
    return KINDS[kind]


def _load_records(kind):
    """Load stored records for one activity type, refusing corrupted files."""

    info = _kind(kind)
    records, is_corrupted = load_json_list(info["file"])

    if is_corrupted:
        raise ApiError(
            f"{info['file']} is corrupted or unreadable. "
            "Fix it before continuing.",
            status=500
        )

    return records


def _for_ui(kind, record):
    """
    Return a copy of a stored record with the common fields the UI relies on.
    Older or partial records (for example ones never analyzed) get safe
    defaults so they can still be listed.
    """

    info = _kind(kind)
    item = dict(record)

    item["id"] = str(record.get(info["id_field"], ""))
    item["kind"] = kind
    item.setdefault("activity_type", info["activity_type"])
    item.setdefault("risk_score", 0)
    item.setdefault("status", "NOT_ANALYZED")
    item.setdefault("reasons", [])

    if item.get("severity") not in SEVERITIES:
        item["severity"] = "UNASSESSED"

    return item


def get_state():
    """Everything the UI needs to render: customers and all stored activity."""

    customers = read_json(CUSTOMER_FILE)

    if customers is None:
        customers = {}

    if not isinstance(customers, dict):
        raise ApiError(
            f"{CUSTOMER_FILE} must contain a JSON object.", status=500
        )

    transactions = [_for_ui("txn", r) for r in _load_records("txn")
                    if isinstance(r, dict)]
    logins = [_for_ui("log", r) for r in _load_records("log")
              if isinstance(r, dict)]

    return {
        "cust": customers,
        "txn": transactions,
        "log": logins,
        # Suspicious activities ranked by the activity ranker (Bubble Sort)
        "ranked": rank_activities(transactions + logins),
        "next_id": {"txn": next_id("txn"), "log": next_id("log")},
        "min_history": MINIMUM_HISTORY_COUNT,
        "weights": RISK_WEIGHTS
    }


def preview(kind, payload):
    """
    Score an activity without saving it or changing any customer profile.
    Used by the UI to update the risk meter as the user types.
    Returns {"ready": False, "message": ...} when the input is incomplete.
    """

    if kind == "txn":
        normalized, error = _validate_and_normalize_transaction(payload)
    elif kind == "log":
        normalized, error = _validate_and_normalize_login(payload)
    else:
        raise ApiError("Unknown activity type.")

    if error:
        return {"ready": False, "message": error}

    customer_id = normalized["customer_id"]

    if kind == "txn":
        analysis = analyze_transaction(customer_id, normalized)
    else:
        analysis = analyze_login(customer_id, normalized)

    risk = calculate_risk_score(analysis)
    severity = classify_severity(risk)

    return {
        "ready": True,
        "risk_score": severity["risk_score"],
        "severity": severity["severity"],
        "status": severity["status"],
        "reasons": risk["reasons"]
    }


def submit(kind, payload):
    """Run an activity through the full processing pipeline and store it."""

    if not isinstance(payload, dict):
        raise ApiError("Invalid request.")

    if kind == "txn":
        result = process_transaction(payload)
    elif kind == "log":
        result = process_login(payload)
    else:
        raise ApiError("Unknown activity type.")

    status = result.get("status")

    if status in REJECTED_STATUSES:
        raise ApiError(
            result.get("message", "The activity could not be processed."),
            status=500 if status == "STORAGE_ERROR" else 400
        )

    return _for_ui(kind, result)


def register_customer(customer_id):
    """Register a new customer with an empty behavioural profile."""

    normalized_id = normalize_customer_id(customer_id)

    if not normalized_id:
        raise ApiError("Customer ID cannot be empty.")

    customers = read_json(CUSTOMER_FILE)

    if customers is not None and not isinstance(customers, dict):
        raise ApiError(
            f"{CUSTOMER_FILE} must contain a JSON object.", status=500
        )

    if customers and normalized_id in customers:
        raise ApiError(f"{normalized_id} is already registered.")

    if not add_customer(normalized_id):
        raise ApiError("Customer could not be saved.", status=500)

    return normalized_id


def next_id(kind):
    """Suggest the next free ID for a transaction (TXN101...) or login."""

    info = _kind(kind)
    used = {
        str(r.get(info["id_field"], "")).strip().upper()
        for r in _load_records(kind)
        if isinstance(r, dict)
    }

    number = 101

    while f"{info['prefix']}{number}" in used:
        number += 1

    return f"{info['prefix']}{number}"


# Demonstration activity for the "Load sample activity" button
SAMPLE_TRANSACTIONS = [
    ("CUST001", 1800, "Kakinada", "Mobile"),
    ("CUST001", 25000, "Mumbai", "Unknown"),
    ("CUST002", 24000, "Hyderabad", "Laptop"),
    ("CUST002", 26000, "Chennai", "Laptop"),
    ("CUST002", 90000, "Hyderabad", "Tablet"),
    ("CUST003", 3000, "Kakinada", "Mobile")
]

SAMPLE_LOGINS = [
    ("CUST001", 3, "Mumbai", "Unknown"),
    ("CUST001", 10, "Hyderabad", "Mobile")
]


def load_sample():
    """
    Process a small set of example activities for registered customers.
    Customers that are not registered are skipped.
    Returns the number of activities processed.
    """

    customers = get_all_customers()
    processed = 0

    for customer_id, amount, location, device in SAMPLE_TRANSACTIONS:
        if customer_id in customers:
            submit("txn", {
                "transaction_id": next_id("txn"),
                "customer_id": customer_id,
                "amount": amount,
                "location": location,
                "device": device
            })
            processed += 1

    for customer_id, hour, location, device in SAMPLE_LOGINS:
        if customer_id in customers:
            submit("log", {
                "login_id": next_id("log"),
                "customer_id": customer_id,
                "login_hour": hour,
                "location": location,
                "device": device
            })
            processed += 1

    if processed == 0:
        raise ApiError(
            "Sample activity needs CUST001, CUST002 or CUST003 "
            "to be registered."
        )

    return processed
