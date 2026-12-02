
from modules.customer_manager import get_customer


# Normalize text for case-insensitive comparison
def normalize_text(value):
    """Strip whitespace and convert to lowercase."""

    if value is None:
        return ""

    return str(value).strip().lower()


# Check whether transaction amount is unusual
def check_transaction_amount(amount, profile):

    average = profile.get("average_transaction")

    if average is None:
        return None

    if average <= 0:
        return None

    if amount > average * 3:
        return {
            "type": "HIGH_TRANSACTION_AMOUNT",
            "message": "Transaction amount is significantly higher than usual.",
            "actual_amount": amount,
            "average_amount": average
        }

    return None


# Check whether location is unusual
def check_location(location, profile):

    usual_locations = profile.get("usual_locations", [])

    if not usual_locations:
        return None

    # Normalize for case-insensitive comparison
    normalized_location = normalize_text(location)
    normalized_usual = [normalize_text(loc) for loc in usual_locations]

    if normalized_location not in normalized_usual:
        return {
            "type": "UNUSUAL_LOCATION",
            "message": "Transaction from an unfamiliar location.",
            "actual_location": location
        }

    return None


# Check whether device is unusual
def check_device(device, profile):

    usual_devices = profile.get("usual_devices", [])

    if not usual_devices:
        return None

    # Normalize for case-insensitive comparison
    normalized_device = normalize_text(device)
    normalized_usual = [normalize_text(dev) for dev in usual_devices]

    if normalized_device not in normalized_usual:
        return {
            "type": "UNKNOWN_DEVICE",
            "message": "Activity detected from an unfamiliar device.",
            "actual_device": device
        }

    return None


# Check whether login hour is unusual
def check_login_hour(login_hour, profile):

    usual_hours = profile.get("usual_login_hours", [])

    if not usual_hours:
        return None

    if login_hour not in usual_hours:
        return {
            "type": "UNUSUAL_LOGIN_TIME",
            "message": "Login occurred outside usual login hours.",
            "actual_login_hour": login_hour
        }

    return None


# Minimum number of activities required for behavioural analysis
MINIMUM_HISTORY_COUNT = 5


# Analyze an incoming transaction
def analyze_transaction(customer_id, transaction):

    profile = get_customer(customer_id)

    if profile is None:
        return {
            "customer_found": False,
            "sufficient_history": False,
            "unusual_activities": [],
            "message": "Customer profile not found."
        }

    if profile.get("transaction_count", 0) < MINIMUM_HISTORY_COUNT:
        return {
            "customer_found": True,
            "sufficient_history": False,
            "unusual_activities": [],
            "message": "Insufficient transaction history."
        }

    unusual_activities = []

    amount_result = check_transaction_amount(
        transaction["amount"], profile
    )

    location_result = check_location(
        transaction["location"], profile
    )

    device_result = check_device(
        transaction["device"], profile
    )

    if amount_result:
        unusual_activities.append(amount_result)

    if location_result:
        unusual_activities.append(location_result)

    if device_result:
        unusual_activities.append(device_result)

    return {
        "customer_found": True,
        "sufficient_history": True,
        "unusual_activities": unusual_activities
    }


# Analyze an incoming login attempt
def analyze_login(customer_id, login):

    profile = get_customer(customer_id)

    if profile is None:
        return {
            "customer_found": False,
            "sufficient_history": False,
            "unusual_activities": [],
            "message": "Customer profile not found."
        }

    # Use login_count for login history threshold
    login_count = profile.get("login_count", 0)

    if login_count < MINIMUM_HISTORY_COUNT:
        return {
            "customer_found": True,
            "sufficient_history": False,
            "unusual_activities": [],
            "message": "Insufficient login history."
        }

    unusual_activities = []

    location_result = check_location(
        login["location"], profile
    )

    device_result = check_device(
        login["device"], profile
    )

    hour_result = check_login_hour(
        login["login_hour"], profile
    )

    if location_result:
        unusual_activities.append(location_result)

    if device_result:
        unusual_activities.append(device_result)

    if hour_result:
        unusual_activities.append(hour_result)

    return {
        "customer_found": True,
        "sufficient_history": True,
        "unusual_activities": unusual_activities
    }