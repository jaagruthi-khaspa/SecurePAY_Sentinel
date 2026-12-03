
# SecurePay Sentinel
# Main Application

import math
from modules.transaction_processor import (
    process_transaction,
    find_duplicate_transactions
)
from modules.login_processor import (
    process_login,
    find_duplicate_logins
)
from modules.behaviour_analyzer import MINIMUM_HISTORY_COUNT
from modules.activity_ranker import (
    rank_activities,
    display_ranked_activities
)
from modules.customer_manager import (
    get_all_customers,
    add_customer,
    normalize_customer_id
)
from utils.file_handler import (
    load_json_list,
    initialize_json_files
)


TRANSACTION_FILE = "transactions.json"
LOGIN_FILE = "login_attempts.json"


def display_menu():
    print("\n========== SECUREPAY SENTINEL ==========")
    print("1. Process New Transaction")
    print("2. Process New Login Attempt")
    print("3. View All Transactions")
    print("4. View All Login Attempts")
    print("5. View Suspicious Activities")
    print("6. View Customer Profiles")
    print("7. Register New Customer")
    print("8. Exit")
    print("========================================")


def report_existing_duplicates():
    """Report pre-existing duplicate IDs without altering historical data."""

    dup_txns = find_duplicate_transactions()
    if dup_txns:
        print(
            "\n[Notice] Pre-existing duplicate transaction ID(s) found "
            f"in {TRANSACTION_FILE}: {', '.join(dup_txns)}"
        )
        print(
            "Existing records are preserved without modification. "
            "New duplicate submissions will be rejected."
        )

    dup_logins = find_duplicate_logins()
    if dup_logins:
        print(
            "\n[Notice] Pre-existing duplicate login ID(s) found "
            f"in {LOGIN_FILE}: {', '.join(dup_logins)}"
        )
        print(
            "Existing records are preserved without modification. "
            "New duplicate submissions will be rejected."
        )


def _display_analysis_result(title, id_label, activity_id, result):
    """Display standardized analysis output for transactions and logins."""

    print(f"\n--- {title} ---")
    print(f"{id_label}:", activity_id)
    print("Customer ID:", result["customer_id"])

    status = result["status"]

    if status in (
        "INVALID_INPUT",
        "DUPLICATE_REJECTED",
        "UNKNOWN_CUSTOMER",
        "STORAGE_ERROR"
    ):
        print("Status:", status)
        print("Message:", result.get("message", "Operation could not complete."))
        return

    print("Risk Score:", result["risk_score"])
    print("Severity:", result["severity"])
    print("Status:", status)

    if status == "INSUFFICIENT_HISTORY":
        print(
            "\nNote: Customer is still in the learning period "
            f"(requires {MINIMUM_HISTORY_COUNT} historical activities "
            "for full behavioural assessment)."
        )
        return

    if result["reasons"]:
        print("\nSuspicious Reasons:")

        for reason in result["reasons"]:
            print(
                "-", reason["activity"],
                ":", reason["explanation"]
            )
    else:
        print("\nNo suspicious activities detected.")


def process_new_transaction():

    print("\n--- NEW TRANSACTION ---")

    # Get and validate transaction ID
    transaction_id = input("Enter Transaction ID: ").strip()

    if not transaction_id:
        print("Error: Transaction ID cannot be empty.")
        return

    # Get and validate customer ID
    customer_id = input("Enter Customer ID: ").strip()

    if not customer_id:
        print("Error: Customer ID cannot be empty.")
        return

    customer_id = normalize_customer_id(customer_id)

    # Get and validate amount
    amount_input = input("Enter Transaction Amount: ").strip()

    try:
        amount = float(amount_input)

        if not math.isfinite(amount) or amount <= 0:
            print("Error: Amount must be a valid number greater than zero.")
            return

    except ValueError:
        print("Error: Invalid amount. Please enter a number.")
        return

    # Get and validate location
    location = input("Enter Transaction Location: ").strip()

    if not location:
        print("Error: Location cannot be empty.")
        return

    location = location.title()

    # Get and validate device
    device = input("Enter Device (Mobile/Laptop): ").strip()

    if not device:
        print("Error: Device cannot be empty.")
        return

    device = device.title()

    # Build transaction dictionary
    transaction = {
        "transaction_id": transaction_id,
        "customer_id": customer_id,
        "amount": amount,
        "location": location,
        "device": device
    }

    result = process_transaction(transaction)

    _display_analysis_result(
        "TRANSACTION ANALYSIS RESULT",
        "Transaction ID",
        result["transaction_id"],
        result
    )


def process_new_login():

    print("\n--- NEW LOGIN ATTEMPT ---")

    # Get and validate login ID
    login_id = input("Enter Login ID: ").strip()

    if not login_id:
        print("Error: Login ID cannot be empty.")
        return

    # Get and validate customer ID
    customer_id = input("Enter Customer ID: ").strip()

    if not customer_id:
        print("Error: Customer ID cannot be empty.")
        return

    customer_id = normalize_customer_id(customer_id)

    # Get and validate location
    location = input("Enter Login Location: ").strip()

    if not location:
        print("Error: Location cannot be empty.")
        return

    location = location.title()

    # Get and validate device
    device = input("Enter Device (Mobile/Laptop): ").strip()

    if not device:
        print("Error: Device cannot be empty.")
        return

    device = device.title()

    # Get and validate login hour
    hour_input = input("Enter Login Hour (0-23): ").strip()

    try:
        login_hour = int(hour_input)

        if login_hour < 0 or login_hour > 23:
            print("Error: Login hour must be between 0 and 23.")
            return

    except ValueError:
        print("Error: Invalid login hour. Please enter a whole number (0-23).")
        return

    # Build login attempt dictionary
    login_attempt = {
        "login_id": login_id,
        "customer_id": customer_id,
        "location": location,
        "device": device,
        "login_hour": login_hour
    }

    result = process_login(login_attempt)

    _display_analysis_result(
        "LOGIN ANALYSIS RESULT",
        "Login ID",
        result["login_id"],
        result
    )


def view_all_transactions():

    transactions, is_corrupted = load_json_list(TRANSACTION_FILE)

    if is_corrupted:
        print("\nError: Unable to display transactions due to invalid JSON.")
        return

    if not transactions:
        print("\nNo transactions found.")
        return

    print("\n--- ALL TRANSACTIONS ---")

    for transaction in transactions:
        print(
            transaction.get("transaction_id", "N/A"),
            "| Customer:", transaction.get("customer_id", "N/A"),
            "| Amount:", transaction.get("amount", "N/A"),
            "| Risk:", transaction.get("risk_score", "Not Analyzed"),
            "| Severity:", transaction.get("severity", "Not Analyzed")
        )


def view_all_login_attempts():

    logins, is_corrupted = load_json_list(LOGIN_FILE)

    if is_corrupted:
        print("\nError: Unable to display login attempts due to invalid JSON.")
        return

    if not logins:
        print("\nNo login attempts found.")
        return

    print("\n--- ALL LOGIN ATTEMPTS ---")

    for login in logins:
        print(
            login.get("login_id", "N/A"),
            "| Customer:", login.get("customer_id", "N/A"),
            "| Location:", login.get("location", "N/A"),
            "| Device:", login.get("device", "N/A"),
            "| Hour:", login.get("login_hour", "N/A"),
            "| Risk:", login.get("risk_score", "Not Analyzed"),
            "| Severity:", login.get("severity", "Not Analyzed")
        )


def view_suspicious_activities():
    """
    Combine transactions and login attempts, then rank them
    by risk score from highest to lowest using Bubble Sort.
    """

    transactions, txn_corrupted = load_json_list(TRANSACTION_FILE)
    if txn_corrupted or transactions is None:
        transactions = []

    for txn in transactions:
        if "activity_type" not in txn:
            txn["activity_type"] = "TRANSACTION"

    logins, login_corrupted = load_json_list(LOGIN_FILE)
    if login_corrupted or logins is None:
        logins = []

    for login in logins:
        if "activity_type" not in login:
            login["activity_type"] = "LOGIN"

    all_activities = transactions + logins

    if not all_activities:
        print("\nNo activities found.")
        return

    ranked = rank_activities(all_activities)

    display_ranked_activities(ranked)


def _format_history_status(count):
    """Return a clear label distinguishing learning period vs assessable history."""

    if count < MINIMUM_HISTORY_COUNT:
        return (
            f"Learning Period ({count}/{MINIMUM_HISTORY_COUNT} "
            "- insufficient history)"
        )

    return (
        f"Sufficient History ({count}/{MINIMUM_HISTORY_COUNT}+ "
        "- fully assessable)"
    )


def view_customer_profiles():

    customers = get_all_customers()

    if not customers:
        print("\nNo customer profiles found.")
        return

    print("\n--- CUSTOMER PROFILES ---")

    for customer_id, profile in customers.items():
        txn_count = profile.get("transaction_count", 0)
        login_count = profile.get("login_count", 0)

        print("\nCustomer ID:", customer_id)
        print("Average Transaction:", profile.get("average_transaction"))
        print("Transaction Count:", txn_count,
              "| Status:", _format_history_status(txn_count))
        print("Login Count:", login_count,
              "| Status:", _format_history_status(login_count))
        print("Usual Locations:", profile.get("usual_locations", []))
        print("Usual Devices:", profile.get("usual_devices", []))
        print("Usual Login Hours:",
              profile.get("usual_login_hours", []))


def register_customer():

    customer_id = input(
        "\nEnter New Customer ID: "
    ).strip()

    if not customer_id:
        print("Error: Customer ID cannot be empty.")
        return

    customer_id = normalize_customer_id(customer_id)

    add_customer(customer_id)


def main():

    # Ensure data files exist and report any pre-existing duplicate IDs
    initialize_json_files()
    report_existing_duplicates()

    while True:

        display_menu()

        try:
            choice = input("Enter your choice: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting SecurePay Sentinel.")
            break

        if choice == "1":
            process_new_transaction()

        elif choice == "2":
            process_new_login()

        elif choice == "3":
            view_all_transactions()

        elif choice == "4":
            view_all_login_attempts()

        elif choice == "5":
            view_suspicious_activities()

        elif choice == "6":
            view_customer_profiles()

        elif choice == "7":
            register_customer()

        elif choice == "8":
            print("\nThank you for using SecurePay Sentinel!")
            break

        else:
            print("\nInvalid choice. Please try again.")


if __name__ == "__main__":
    main() 

