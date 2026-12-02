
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
