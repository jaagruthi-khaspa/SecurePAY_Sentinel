
# SecurePay Sentinel
# Transaction Processor

import math
from modules.behaviour_analyzer import analyze_transaction
from modules.risk_calculator import calculate_risk_score
from modules.severity_classifier import classify_severity
from modules.customer_manager import (
    get_customer,
    normalize_customer_id,
    update_customer_after_transaction
)
from utils.file_handler import (
    load_json_list,
    has_record_id,
    find_duplicate_ids,
    write_json
)


TRANSACTION_FILE = "transactions.json"


# Check if a transaction ID already exists in stored records
def is_duplicate_transaction(transaction_id):
    """Check for duplicate transaction IDs in transactions.json."""

    transactions, is_corrupted = load_json_list(TRANSACTION_FILE)

    if is_corrupted or transactions is None:
        return False

    return has_record_id(transactions, "transaction_id", transaction_id)


# Find any duplicate transaction IDs already present in stored records
def find_duplicate_transactions():
    """Return duplicate transaction IDs found in transactions.json."""

    transactions, is_corrupted = load_json_list(TRANSACTION_FILE)

    if is_corrupted or transactions is None:
        return []

    return find_duplicate_ids(transactions, "transaction_id")


def _build_rejected_result(transaction_id, customer_id, amount,
                           location, device, status, severity, message):
    """Build a standardized error or rejection result dictionary."""

    return {
        "transaction_id": transaction_id,
        "customer_id": customer_id,
        "amount": amount,
        "location": location,
        "device": device,
        "risk_score": 0,
        "severity": severity,
        "status": status,
        "reasons": [],
        "message": message
    }


def _validate_and_normalize_transaction(transaction):
    """
    Validate required transaction fields and normalize text inputs.
    Returns (normalized_txn, error_message).
    """

    if not isinstance(transaction, dict):
        return None, "Transaction data must be a dictionary."

    raw_txn_id = transaction.get("transaction_id")
    raw_cust_id = transaction.get("customer_id")
    raw_amount = transaction.get("amount")
    raw_location = transaction.get("location")
    raw_device = transaction.get("device")

    transaction_id = (
        str(raw_txn_id).strip() if raw_txn_id is not None else ""
    )
    if not transaction_id:
        return None, "Transaction ID cannot be empty."

    customer_id = normalize_customer_id(raw_cust_id)
    if not customer_id:
        return None, "Customer ID cannot be empty."

    if isinstance(raw_amount, bool) or raw_amount is None:
        return None, "Invalid transaction amount. Must be a positive number."

    try:
        amount_value = float(raw_amount)
    except (TypeError, ValueError):
        return None, "Invalid transaction amount. Please enter a valid number."

    if not math.isfinite(amount_value) or amount_value <= 0:
        return None, "Transaction amount must be greater than zero."

    # Keep integer type if originally int, otherwise float
    if isinstance(raw_amount, int):
        normalized_amount = raw_amount
    else:
        normalized_amount = amount_value

    location = (
        str(raw_location).strip().title()
        if raw_location is not None else ""
    )
    if not location:
        return None, "Transaction location cannot be empty."

    device = (
        str(raw_device).strip().title()
        if raw_device is not None else ""
    )
    if not device:
        return None, "Device name cannot be empty."

    return {
        "transaction_id": transaction_id,
        "customer_id": customer_id,
        "amount": normalized_amount,
        "location": location,
        "device": device
    }, None


def process_transaction(transaction):
    """
    Process a single transaction through the full pipeline:
    1. Validate and normalize input fields.
    2. Load stored transactions safely and check for duplicates.
    3. Validate customer exists.
    4. Analyze customer behaviour.
    5. Calculate risk score.
    6. Classify severity.
    7. Store the result.
    8. Update customer profile (without trusting suspicious attributes).
    """

    # Step 1: Validate and normalize inputs
    normalized_txn, error_message = _validate_and_normalize_transaction(
        transaction
    )

    if error_message:
        raw = transaction if isinstance(transaction, dict) else {}
        return _build_rejected_result(
            str(raw.get("transaction_id", "")).strip(),
            normalize_customer_id(raw.get("customer_id", "")),
            raw.get("amount", 0),
            str(raw.get("location", "")).strip(),
            str(raw.get("device", "")).strip(),
            status="INVALID_INPUT",
            severity="N/A",
            message=error_message
        )

    transaction_id = normalized_txn["transaction_id"]
    customer_id = normalized_txn["customer_id"]

    # Step 2: Load stored transactions and check for duplicate ID
    transactions, is_corrupted = load_json_list(TRANSACTION_FILE)

    if is_corrupted:
        return _build_rejected_result(
            transaction_id,
            customer_id,
            normalized_txn["amount"],
            normalized_txn["location"],
            normalized_txn["device"],
            status="STORAGE_ERROR",
            severity="N/A",
            message=(
                "Transaction file is corrupted or unreadable. "
                "Processing aborted to protect existing data."
            )
        )

    if has_record_id(transactions, "transaction_id", transaction_id):
        return _build_rejected_result(
            transaction_id,
            customer_id,
            normalized_txn["amount"],
            normalized_txn["location"],
            normalized_txn["device"],
            status="DUPLICATE_REJECTED",
            severity="N/A",
            message="Transaction rejected: duplicate transaction ID."
        )

    # Step 3: Validate customer exists
    profile = get_customer(customer_id)

    if profile is None:
        return _build_rejected_result(
            transaction_id,
            customer_id,
            normalized_txn["amount"],
            normalized_txn["location"],
            normalized_txn["device"],
            status="UNKNOWN_CUSTOMER",
            severity="UNASSESSED",
            message="Transaction rejected: customer not found."
        )

    # Step 4: Analyze customer behaviour
    analysis_result = analyze_transaction(
        customer_id,
        normalized_txn
    )

    # Step 5: Calculate risk score
    risk_result = calculate_risk_score(analysis_result)

    # Step 6: Classify severity
    severity_result = classify_severity(risk_result)

    # Step 7: Prepare final result
    final_result = {
        "transaction_id": transaction_id,
        "customer_id": customer_id,
        "amount": normalized_txn["amount"],
        "location": normalized_txn["location"],
        "device": normalized_txn["device"],
        "risk_score": severity_result["risk_score"],
        "severity": severity_result["severity"],
        "status": severity_result["status"],
        "reasons": risk_result["reasons"],
        "activity_type": "TRANSACTION"
    }

    # Step 8: Store transaction result
    transactions.append(final_result)

    if not write_json(TRANSACTION_FILE, transactions):
        print("Warning: Transaction result could not be saved.")

    # Step 9: Update customer behavioural profile
    suspicious_types = [
        a["type"] for a in analysis_result.get(
            "unusual_activities", []
        )
    ]

    is_suspicious_location = "UNUSUAL_LOCATION" in suspicious_types
    is_suspicious_device = "UNKNOWN_DEVICE" in suspicious_types
    is_suspicious_amount = "HIGH_TRANSACTION_AMOUNT" in suspicious_types

    update_customer_after_transaction(
        customer_id,
        normalized_txn,
        is_suspicious_location=is_suspicious_location,
        is_suspicious_device=is_suspicious_device,
        is_suspicious_amount=is_suspicious_amount
    )

    return final_result
