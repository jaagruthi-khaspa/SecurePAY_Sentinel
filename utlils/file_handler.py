
import json
import os


# Get the project root directory
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATA_DIR = os.path.join(BASE_DIR, "data")


# Check whether a data file exists in the data directory
def file_exists(filename):
    file_path = os.path.join(DATA_DIR, filename)
    return os.path.exists(file_path)


# Read data from a JSON file
def read_json(filename):

    file_path = os.path.join(DATA_DIR, filename)

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data

    except FileNotFoundError:
        print(f"Error: {filename} not found.")
        return None

    except json.JSONDecodeError:
        print(f"Error: {filename} contains invalid JSON.")
        return None

    except OSError as error:
        print(f"Error reading {filename}: {error}")
        return None


# Write data into a JSON file
def write_json(filename, data):

    os.makedirs(DATA_DIR, exist_ok=True)
    file_path = os.path.join(DATA_DIR, filename)

    try:
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        return True

    except (OSError, TypeError) as error:
        print(f"Error writing {filename}: {error}")
        return False


# Initialize JSON files if they do not exist
def initialize_json_files():

    os.makedirs(DATA_DIR, exist_ok=True)

    default_data = {
        "customers.json": {},
        "transactions.json": [],
        "login_attempts.json": []
    }

    for filename, default_content in default_data.items():

        file_path = os.path.join(DATA_DIR, filename)

        if not os.path.exists(file_path):
            write_json(filename, default_content)

    print("JSON files initialized successfully.")
# Load a list-based JSON file while distinguishing missing vs malformed files
def load_json_list(filename):
    """
    Return (records, is_corrupted).
    If file does not exist, returns ([], False).
    If file exists but has invalid JSON or wrong structure, returns (None, True).
    """

    if not file_exists(filename):
        return [], False

    data = read_json(filename)

    if data is None:
        return None, True

    if not isinstance(data, list):
        print(f"Error: {filename} must contain a JSON list.")
        return None, True

    return data, False


# Check whether a record with the given ID already exists (case-insensitive)
def has_record_id(records, id_field, target_id):
    """Return True if target_id exists in records (ignoring surrounding spaces and case)."""

    if not records or not target_id:
        return False

    normalized_target = str(target_id).strip().lower()

    for record in records:
        if isinstance(record, dict) and id_field in record:
            existing_id = str(record.get(id_field, "")).strip().lower()
            if existing_id == normalized_target:
                return True

    return False


# Find all duplicate IDs already present in a list of records
def find_duplicate_ids(records, id_field):
    """Return a list of duplicate IDs found in existing records without modifying them."""

    if not records:
        return []

    seen = {}
    duplicates = []

    for record in records:
        if not isinstance(record, dict):
            continue

        raw_id = record.get(id_field)
        if raw_id is None:
            continue

        key = str(raw_id).strip().lower()
        if not key:
            continue

        if key in seen:
            if seen[key] == 1:
                duplicates.append(str(raw_id).strip())
            seen[key] += 1
        else:
            seen[key] = 1

    return duplicates

