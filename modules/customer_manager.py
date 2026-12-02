
import math
from utils.file_handler import read_json, write_json


CUSTOMER_FILE = "customers.json"


# Normalize customer ID: strip whitespace, convert to uppercase
def normalize_customer_id(customer_id):
    """Standardize customer ID format."""

    if customer_id is None:
        return ""

    return str(customer_id).strip().upper()


# Retrieve a customer's profile
def get_customer(customer_id):

    customers = read_json(CUSTOMER_FILE)

    if not isinstance(customers, dict):
        return None

    # Normalize for consistent lookup
    normalized_id = normalize_customer_id(customer_id)

    if normalized_id in customers:
        return customers[normalized_id]

    return None


# Register a new customer
def add_customer(customer_id):

    customers = read_json(CUSTOMER_FILE)

    if not isinstance(customers, dict):
        return False

    # Normalize customer ID
    normalized_id = normalize_customer_id(customer_id)

    if not normalized_id:
        print("Customer ID cannot be empty.")
        return False

    if normalized_id in customers:
        print("Customer already exists!")
        return False

    # Default profile for a new customer
    new_customer = {
        "average_transaction": None,
        "usual_locations": [],
        "usual_devices": [],
        "usual_login_hours": [],
        "transaction_count": 0,
        "login_count": 0
    }

    customers[normalized_id] = new_customer

    if write_json(CUSTOMER_FILE, customers):
        print("Customer registered successfully!")
        return True

    return False


# Update an existing customer's profile
def update_customer(customer_id, updated_data):

    customers = read_json(CUSTOMER_FILE)

    if not isinstance(customers, dict):
        return False

    # Normalize customer ID
    normalized_id = normalize_customer_id(customer_id)

    if normalized_id not in customers:
        print("Customer not found!")
        return False

    customers[normalized_id].update(updated_data)

    if write_json(CUSTOMER_FILE, customers):
        print("Customer profile updated successfully!")
        return True

    return False


# Retrieve all customer profiles
def get_all_customers():

    customers = read_json(CUSTOMER_FILE)

    if not isinstance(customers, dict):
        return {}

    return customers


# Display all customers
def display_customers():

    customers = get_all_customers()

    if not customers:
        print("\nNo customer profiles found.")
        return

    for customer_id, profile in customers.items():

        print("\nCustomer ID:", customer_id)
        print("Average Transaction:",
              profile.get("average_transaction"))

        print("Transaction Count:",
              profile.get("transaction_count", 0))

        print("Login Count:",
              profile.get("login_count", 0))

        print("Usual Locations:",
              profile.get("usual_locations", []))

        print("Usual Devices:",
              profile.get("usual_devices", []))

        print("Usual Login Hours:",
              profile.get("usual_login_hours", []))


# Helper: check if a value already exists in a list (case-insensitive)
def _is_in_list_normalized(value, items):
    """Check if value exists in list using case-insensitive comparison."""

    normalized_value = str(value).strip().lower()

    for item in items:
        if str(item).strip().lower() == normalized_value:
            return True

    return False


# Helper: add a normalized label to a trusted profile list if not suspicious
def _add_trusted_value(profile, field_name, raw_value, is_suspicious):
    """Add a cleaned title-case value to a profile list when trusted."""

    if not raw_value or is_suspicious:
        return

    cleaned_value = str(raw_value).strip()
    if not cleaned_value:
        return

    trusted_list = profile.setdefault(field_name, [])

    if not _is_in_list_normalized(cleaned_value, trusted_list):
        trusted_list.append(cleaned_value.title())


# Update customer profile after a transaction is processed
def update_customer_after_transaction(customer_id, transaction,
                                      is_suspicious_location=False,
                                      is_suspicious_device=False,
                                      is_suspicious_amount=False):
    """
    Update the customer's behavioural profile after a transaction.

    Rules:
    - Always increment transaction_count.
    - Update running average when the amount is valid and NOT flagged as
      anomalously high (prevents suspicious spikes from distorting the baseline).
    - Only add location to usual_locations if NOT suspicious.
    - Only add device to usual_devices if NOT suspicious.
    - During learning period (count < 5), locations, devices, and amounts
      are learned normally since behavioural analysis is deferred.

    Running Average Formula:
        new_avg = (old_avg * old_count + new_amount) / (old_count + 1)
    """

    customers = read_json(CUSTOMER_FILE)

    if not isinstance(customers, dict):
        return False

    normalized_id = normalize_customer_id(customer_id)

    if normalized_id not in customers:
        return False

    profile = customers[normalized_id]

    old_count = profile.get("transaction_count", 0)
    old_average = profile.get("average_transaction")
    amount = transaction.get("amount")

    # Validate numeric amount before updating running average
    valid_amount = (
        isinstance(amount, (int, float))
        and not isinstance(amount, bool)
        and math.isfinite(amount)
        and amount > 0
    )

    # --- Update running average ---
    # Do not allow suspiciously high amounts to skew the customer's baseline
    if valid_amount and not is_suspicious_amount:
        if old_average is None or old_count == 0:
            new_average = amount
        else:
            new_average = (
                (old_average * old_count + amount) / (old_count + 1)
            )
        profile["average_transaction"] = round(new_average, 2)

    # --- Increment transaction count ---
    profile["transaction_count"] = old_count + 1

    # --- Update usual locations and devices (only if not suspicious) ---
    _add_trusted_value(
        profile,
        "usual_locations",
        transaction.get("location", ""),
        is_suspicious_location
    )
    _add_trusted_value(
        profile,
        "usual_devices",
        transaction.get("device", ""),
        is_suspicious_device
    )

    customers[normalized_id] = profile

    return write_json(CUSTOMER_FILE, customers)


# Update customer profile after a login attempt is processed
def update_customer_after_login(customer_id, login,
                                is_suspicious_location=False,
                                is_suspicious_device=False,
                                is_suspicious_hour=False):
    """
    Update the customer's profile after a login attempt.

    Rules:
    - Always increment login_count.
    - Only add location if NOT suspicious.
    - Only add device if NOT suspicious.
    - Only add login_hour if valid and NOT suspicious.
    - During learning period (login_count < 5), all valid data is added.
    """

    customers = read_json(CUSTOMER_FILE)

    if not isinstance(customers, dict):
        return False

    normalized_id = normalize_customer_id(customer_id)

    if normalized_id not in customers:
        return False

    profile = customers[normalized_id]

    # --- Increment login count ---
    old_login_count = profile.get("login_count", 0)
    profile["login_count"] = old_login_count + 1

    # --- Update usual locations and devices (only if not suspicious) ---
    _add_trusted_value(
        profile,
        "usual_locations",
        login.get("location", ""),
        is_suspicious_location
    )
    _add_trusted_value(
        profile,
        "usual_devices",
        login.get("device", ""),
        is_suspicious_device
    )

    # --- Update usual login hours ---
    login_hour = login.get("login_hour")

    if (
        isinstance(login_hour, int)
        and not isinstance(login_hour, bool)
        and 0 <= login_hour <= 23
        and not is_suspicious_hour
    ):
        usual_hours = profile.setdefault("usual_login_hours", [])

        if login_hour not in usual_hours:
            usual_hours.append(login_hour)
            usual_hours.sort()

    customers[normalized_id] = profile

    return write_json(CUSTOMER_FILE, customers)