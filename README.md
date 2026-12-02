# SecurePay Sentinel

A lightweight, rule-based, customer-specific suspicious activity monitoring system for digital payments and login attempts, built in Python using only the standard library.

---

## Table of Contents

1. [Project Introduction](#1-project-introduction)
2. [Problem Statement](#2-problem-statement)
3. [Project Objectives](#3-project-objectives)
4. [Features](#4-features)
5. [Technologies Used](#5-technologies-used)
6. [Project Folder Structure](#6-project-folder-structure)
7. [System Architecture](#7-system-architecture)
8. [Module Descriptions](#8-module-descriptions)
9. [Risk Scoring Mechanism](#9-risk-scoring-mechanism)
10. [Severity Classification](#10-severity-classification)
11. [Algorithms and Data Structures](#11-algorithms-and-data-structures)
12. [How to Install and Run](#12-how-to-install-and-run)
13. [Example Input and Output](#13-example-input-and-output)
14. [Testing Instructions](#14-testing-instructions)
15. [Limitations](#15-limitations)
16. [Future Enhancements](#16-future-enhancements)
17. [Disclaimer](#disclaimer)

---

## 1. Project Introduction

**SecurePay Sentinel** is an academic Python application designed to monitor and evaluate digital payment transactions and account login attempts on a per-customer basis. Rather than applying identical static thresholds to every user, the system builds and maintains an individual behavioural profile for each customer—tracking average transaction amounts, usual locations, trusted devices, and typical login hours.

When a new transaction or login attempt arrives, SecurePay Sentinel compares it against the customer's historical baseline, detects behavioural anomalies, computes a weighted risk score, assigns a human-readable severity level, and persists the analyzed record to JSON storage for auditing and ranked review.

---

## 2. Problem Statement

With the rapid adoption of digital wallets, online banking, and instant payment platforms, financial fraud and unauthorized account access have become increasingly common. Modern payment ecosystems require timely fraud detection mechanisms to flag suspicious behaviour before significant financial loss occurs.

However, enterprise machine-learning (ML) fraud detection systems often demand large labeled datasets, complex feature-engineering pipelines, external libraries, and substantial compute resources—making them difficult to understand, deploy, or inspect in an academic or small-scale prototype setting.

**SecurePay Sentinel** addresses this gap by providing a transparent, deterministic, rule-based alternative. Every flagged transaction or login attempt is backed by clear rules, explicit point weights, and human-readable explanations, making the system easy to audit, test, and extend using core Python fundamentals.

---

## 3. Project Objectives

- **Maintain Customer Profiles:** Store and manage individual customer baselines (average transaction amount, usual locations, usual devices, usual login hours, and transaction count).
- **Sequential Activity Processing:** Process incoming payment transactions and login attempts one at a time through a structured validation and analysis pipeline.
- **Behavioural Comparison:** Compare each incoming event against the specific customer's recorded historical behaviour.
- **Anomaly Detection:** Flag unusual transaction amounts, unfamiliar geographic locations, unrecognized devices, and out-of-pattern login hours.
- **Weighted Risk Scoring:** Aggregate detected anomalies into a bounded numerical risk score (0–100).
- **Severity Classification:** Map numeric risk scores into actionable severity tiers (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`, or `UNASSESSED`).
- **Suspicious Activity Ranking:** Sort and display assessed suspicious events in descending order of risk score so analysts can prioritize the highest-risk items first.
- **Persistent JSON Storage:** Save customer profiles, analyzed transactions, and analyzed login attempts in structured JSON files.
- **Interactive CLI:** Provide an intuitive Command-Line Interface (CLI) for executing workflows and inspecting stored records.

---

## 4. Features

- **Transaction Processing:** Evaluates payment amount, location, and device against customer history and records full analysis results.
- **Login Attempt Processing:** Evaluates login location, device, and login hour (0–23) to detect potential account-takeover indicators.
- **Customer-Specific Behavioural Analysis:** Uses each customer's own baseline instead of one-size-fits-all global limits.
- **Weighted Risk Scoring:** Computes transparent, additive risk scores capped at a maximum of `100`.
- **Threshold-Based Severity Classification:** Categorizes events into `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`, or `UNASSESSED`.
- **Suspicious Activity Ranking:** Ranks analyzed suspicious activities from highest to lowest risk score using Bubble Sort.
- **Duplicate Prevention:** Scans existing stored records to prevent duplicate `transaction_id` or `login_id` entries from being processed twice.
- **Input Normalization:** Trims whitespace and normalizes text fields (such as locations and device names) to ensure consistent comparisons.
- **Customer Profile Auto-Update (Running Average):** Automatically updates a customer's `average_transaction`, `transaction_count`, `usual_locations`, `usual_devices`, and `usual_login_hours` after valid activity.
- **Learning Period for New Customers:** Enforces a warm-up threshold (`transaction_count < 5`) during which new customers are marked `INSUFFICIENT_HISTORY` / `UNASSESSED` while their baseline profile is built, avoiding false positives on early activity.

---

## 5. Technologies Used

| Technology | Purpose |
| :--- | :--- |
| **Python 3.x** | Core application logic, modular architecture, and CLI |
| **JSON (`json` module)** | Lightweight, human-readable persistent data storage |
| **Unit Testing (`unittest`)** | Automated verification of modules and edge cases |
| **Python Standard Library** | Zero third-party dependencies (`os`, `json`, `unittest`, etc.) |

---

## 6. Project Folder Structure

```text
SecurePay-Sentinel/
├── data/
│   ├── customers.json
│   ├── transactions.json
│   └── login_attempts.json
├── modules/
│   ├── __init__.py
│   ├── customer_manager.py
│   ├── behaviour_analyzer.py
│   ├── transaction_processor.py
│   ├── login_processor.py
│   ├── risk_calculator.py
│   ├── severity_classifier.py
│   └── activity_ranker.py
├── utils/
│   ├── __init__.py
│   └── file_handler.py
├── tests/
│   ├── __init__.py
│   └── test_cases.py
├── main.py
└── README.md
```

---

## 7. System Architecture

SecurePay Sentinel follows a modular, layered pipeline architecture. Each incoming transaction or login attempt passes sequentially through seven stages:

**Pipeline Stages:**
1. **Input:** Receive transaction or login fields from the CLI (or direct function call).
2. **Validation:** Verify required fields, numeric bounds (e.g., positive amount, valid login hour `0–23`), input normalization, and duplicate ID checks.
3. **Behaviour Analysis:** Retrieve the customer's profile and compare event attributes against historical baselines (respecting the 5-transaction learning period).
4. **Risk Calculation:** Assign weighted risk points to each detected anomaly and cap the total score at `100`.
5. **Severity Classification:** Convert the numeric score and analysis status into a severity label.
6. **Storage:** Append the enriched record to `transactions.json` or `login_attempts.json` and update the customer's profile in `customers.json`.
7. **Ranking:** Filter assessed suspicious events (`risk_score > 0`) and sort them in descending order of risk score for review.

### Text-Based Data Flow Diagram

```text
+-------------------+
|   CLI / User      |
|     Input         |
+---------+---------+
          |
          v
+-------------------+     Invalid / Duplicate     +--------------------+
|    Validation     | --------------------------> | Reject / Notify    |
| & Normalization   |                             +--------------------+
+---------+---------+
          | Valid
          v
+-------------------+     Reads Profile           +--------------------+
|    Behaviour      | <-------------------------- | data/              |
|    Analyzer       |                             | customers.json     |
+---------+---------+                             +--------------------+
          | Unusual Activities List
          v
+-------------------+
|  Risk Calculator  | (Weighted Sum, Max 100)
+---------+---------+
          | Risk Score + Reasons
          v
+-------------------+
|     Severity      | (LOW / MEDIUM / HIGH / CRITICAL / UNASSESSED)
|    Classifier     |
+---------+---------+
          | Final Result Record
          v
+-------------------+     Writes Logs             +--------------------+
|     Storage &     | --------------------------> | transactions.json  |
|  Profile Update   |                             | login_attempts.json|
+---------+---------+                             +--------------------+
          |
          v
+-------------------+
|  Activity Ranker  | (Bubble Sort: Highest Risk Score First)
+-------------------+
```

---

## 8. Module Descriptions

### `utils/file_handler.py`
Handles all file-system interactions for JSON persistence inside the `data/` directory.
- Provides `read_json(filename)` and `write_json(filename, data)` with error handling for missing files, invalid JSON, and I/O failures.
- Provides `initialize_json_files()` to create the `data/` folder and default empty structures (`{}` for `customers.json`, `[]` for `transactions.json` and `login_attempts.json`) if missing.

### `modules/customer_manager.py`
Manages customer behavioural profiles stored in `data/customers.json`.
- Implements CRUD operations: `get_customer()`, `add_customer()`, `update_customer()`, `get_all_customers()`, and `display_customers()`.
- Updates customer profiles after transactions and login attempts, adding newly observed locations, devices, or login hours and recalculating `average_transaction` via a running average.

### `modules/behaviour_analyzer.py`
Compares incoming events against a customer's stored historical baseline.
- `check_transaction_amount()`: Flags amounts greater than `3x` the customer's `average_transaction`.
- `check_location()`: Flags locations not present in `usual_locations`.
- `check_device()`: Flags devices not present in `usual_devices`.
- `check_login_hour()`: Flags login hours not present in `usual_login_hours`.
- Enforces separate customer learning periods (`transaction_count < 5` for transactions; `login_count < 5` for logins) and handles unknown customer IDs gracefully.

### `modules/transaction_processor.py`
Orchestrates the end-to-end transaction monitoring pipeline.
- Validates and normalizes incoming transaction fields (`customer_id`, `location`, `device`).
- Checks for duplicate `transaction_id` values before processing (`DUPLICATE_REJECTED`).
- Protects against overwriting corrupted/malformed JSON files (`STORAGE_ERROR`).
- Invokes behaviour analysis, risk calculation, and severity classification in sequence.
- Saves the resulting transaction object to `data/transactions.json` and updates the customer profile without trusting flagged anomalous attributes.

### `modules/login_processor.py`
Orchestrates the end-to-end login attempt monitoring pipeline.
- Validates `login_hour` (`0–23` integer) and normalizes text fields.
- Checks for duplicate `login_id` values before processing (`DUPLICATE_REJECTED`).
- Evaluates login location, device, and hour via `analyze_login()`, calculates risk, classifies severity, persists results to `data/login_attempts.json`, and updates `login_count` and trusted login attributes.

### `modules/risk_calculator.py`
Computes a numeric risk score from the list of anomalies returned by the behaviour analyzer.
- Maps each anomaly type to its configured point weight in `RISK_WEIGHTS`.
- Generates structured reason entries (`activity`, `points`, `explanation`) and caps the final score at `100`.
- Preserves special statuses such as `UNKNOWN_CUSTOMER` and `INSUFFICIENT_HISTORY` with a score of `0`.

### `modules/severity_classifier.py`
Translates the numeric risk score and analysis status into a clear severity tier.
- Assigns `UNASSESSED` when status is not `ANALYZED`.
- Maps analyzed scores to `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` based on fixed thresholds.

### `modules/activity_ranker.py`
Prioritizes suspicious records for analyst inspection.
- Filters out unassessed records and zero-risk events (`status == "ANALYZED"` and `risk_score > 0`).
- Uses an explicit **Bubble Sort** implementation to order combined suspicious transactions and login attempts from highest `risk_score` to lowest, displaying activity type, ID, customer ID, score, severity, and reasons.

### `main.py`
Serves as the interactive Command-Line Interface (CLI) entry point for SecurePay Sentinel, offering an 8-option menu to cover transactions, login attempts, customer profiles, and ranked alerts:
1. Process New Transaction
2. Process New Login Attempt
3. View All Transactions
4. View All Login Attempts
5. View Suspicious Activities
6. View Customer Profiles
7. Register New Customer
8. Exit

### Customer Learning Period & Historical Data Handling
- **First 5 Transactions / Logins (Onboarding Window):** New customers start with `transaction_count = 0` and `login_count = 0`. While `count < 5`, incoming activities are marked `INSUFFICIENT_HISTORY` / `UNASSESSED` (`risk_score = 0`). During these first five transactions (or logins), the system learns the customer's baseline (`average_transaction` via running average, `usual_locations`, `usual_devices`, and `usual_login_hours`).
- **Sufficient History (Count >= 5):** Starting from the 6th transaction (or 6th login), activities become fully assessable (`ANALYZED`). Any flagged suspicious attribute (`UNUSUAL_LOCATION`, `UNKNOWN_DEVICE`, `UNUSUAL_LOGIN_TIME`, or `HIGH_TRANSACTION_AMOUNT`) is **not** added to the customer's trusted baseline so suspicious activities cannot become trusted behaviour.
- **Pre-Existing Duplicate Records:** `data/transactions.json` contains a pre-existing duplicate ID (`TXN103`, recorded for `CUST003` and `CUST004` prior to duplicate enforcement). Existing records are preserved untouched for audit integrity, reported on CLI startup, and all new duplicate `transaction_id` or `login_id` submissions are rejected.

---

## 9. Risk Scoring Mechanism

Each detected behavioural anomaly contributes a fixed weight toward the activity's total risk score. Multiple anomalies accumulate additively and are capped at a maximum score of **100**.

| Anomaly Indicator | Trigger Condition | Risk Weight |
| :--- | :--- | :---: |
| `HIGH_TRANSACTION_AMOUNT` | Transaction amount `> 3 × average_transaction` | **40** |
| `UNUSUAL_LOCATION` | Location not found in customer's `usual_locations` | **30** |
| `UNUSUAL_LOGIN_TIME` | Login hour not found in customer's `usual_login_hours` | **25** |
| `UNKNOWN_DEVICE` | Device not found in customer's `usual_devices` | **20** |

- **Score Formula:** `risk_score = min(sum(weights of triggered indicators), 100)`
- **Maximum Possible Score:** `100` (e.g., `40 + 30 + 20 = 90` for a high-amount transaction from an unfamiliar location and device; `30 + 25 + 20 = 75` for a suspicious login across all three login checks).

---

## 10. Severity Classification

Once a risk score is computed, `severity_classifier.py` assigns a severity tier according to the event's status and score range:

| Severity Level | Risk Score Range | Condition / Meaning |
| :--- | :---: | :--- |
| **UNASSESSED** | `N/A` (Score `0`) | Customer not found (`UNKNOWN_CUSTOMER`) or still in the `< 5` transaction learning period (`INSUFFICIENT_HISTORY`) |
| **LOW** | `0 – 24` | Normal behaviour or a single minor indicator (e.g., unknown device alone = `20`) |
| **MEDIUM** | `25 – 49` | Moderate anomaly (e.g., unusual login time = `25`, unusual location = `30`, or high amount = `40`) |
| **HIGH** | `50 – 74` | Multiple concurrent anomalies (e.g., high amount + unknown device = `60`, or high amount + unusual location = `70`) |
| **CRITICAL** | `75 – 100` | Severe multi-factor anomaly (e.g., high amount + unusual location + unknown device = `90`, or all three login flags = `75`) |

---

## 11. Algorithms and Data Structures

### 1. Dictionaries (Hash Maps)
Used for **O(1)** average-time lookups by key:
- **Customer Profiles (`customers.json`):** Keyed by `customer_id` (e.g., `"CUST001"`), mapping directly to that user's profile dictionary.
- **Risk Weights (`RISK_WEIGHTS`):** Maps anomaly type strings (`"HIGH_TRANSACTION_AMOUNT"`) to integer point values (`40`).

```python
RISK_WEIGHTS = {
    "HIGH_TRANSACTION_AMOUNT": 40,
    "UNUSUAL_LOCATION": 30,
    "UNKNOWN_DEVICE": 20,
    "UNUSUAL_LOGIN_TIME": 25
}
```

### 2. Lists
Used to store ordered collections and historical baselines:
- `transactions.json` and `login_attempts.json` are stored as lists of event dictionaries.
- Inside each customer profile, `usual_locations`, `usual_devices`, and `usual_login_hours` are maintained as lists so membership checks (`item not in usual_list`) are straightforward.

### 3. Bubble Sort (Activity Ranking)
Used in `activity_ranker.py` to sort suspicious activities in descending order of `risk_score`. Adjacent elements are compared and swapped whenever a lower score precedes a higher score (`O(n^2)` time complexity, simple and dependency-free for academic clarity):

```python
for i in range(n):
    for j in range(0, n - i - 1):
        if suspicious_activities[j]["risk_score"] < suspicious_activities[j + 1]["risk_score"]:
            suspicious_activities[j], suspicious_activities[j + 1] = (
                suspicious_activities[j + 1],
                suspicious_activities[j],
            )
```

### 4. Sequential Search (Duplicate Detection)
Before saving a new transaction or login attempt, the processor iterates linearly (`O(n)`) over existing records in `transactions.json` or `login_attempts.json` to verify that the incoming `transaction_id` or `login_id` does not already exist.

### 5. Running Average Formula (Profile Auto-Update)
When a valid transaction of `new_amount` is processed for a customer with existing `old_average` and `old_count`, the updated baseline average is computed incrementally without re-reading all historical transactions:

$$\text{new\_average} = \frac{(\text{old\_average} \times \text{old\_count}) + \text{new\_amount}}{\text{old\_count} + 1}$$

For example, if a customer has an average of `2000` over `5` transactions and makes a `2600` transaction, the new average becomes `((2000 * 5) + 2600) / 6 = 2100.0` with `transaction_count = 6`.

---

## 12. How to Install and Run

### Prerequisites
- **Python 3.x** installed and available on your system `PATH`.
- **No external packages required** (`pip install` is not needed; only Python standard library modules are used).

### Running the Application
1. Clone or download the project repository and navigate to the project root directory (`SecurePay-Sentinel/`):
   ```bash
   cd SecurePay-Sentinel
   ```
2. Launch the CLI application:
   ```bash
   python main.py
   ```
   *(On some systems, use `python3 main.py`.)*

---

## 13. Example Input and Output

### Sample Transaction Processing Session

```text
========== SECUREPAY SENTINEL ==========
1. Process New Transaction
2. Process New Login Attempt
3. View All Transactions
4. View All Login Attempts
5. View Suspicious Activities
6. View Customer Profiles
7. Register New Customer
8. Exit
========================================
Enter your choice: 1

--- NEW TRANSACTION ---
Enter Transaction ID: TXN102
Enter Customer ID: CUST001
Enter Transaction Amount: 25000
Enter Transaction Location: Mumbai
Enter Device (Mobile/Laptop): Unknown

--- TRANSACTION ANALYSIS RESULT ---
Transaction ID: TXN102
Customer ID: CUST001
Risk Score: 90
Severity: CRITICAL
Status: ANALYZED

Suspicious Reasons:
- HIGH_TRANSACTION_AMOUNT : Transaction amount is significantly higher than usual.
- UNUSUAL_LOCATION : Transaction from an unfamiliar location.
- UNKNOWN_DEVICE : Activity detected from an unfamiliar device.
```

### Sample Suspicious Activity Ranking Output

```text
Enter your choice: 5

--- RANKED SUSPICIOUS ACTIVITIES ---

1. [TRANSACTION] TXN102 | Customer: CUST001 | Risk: 90 | Severity: CRITICAL
   - HIGH_TRANSACTION_AMOUNT: Transaction amount is significantly higher than usual.
   - UNUSUAL_LOCATION: Transaction from an unfamiliar location.
   - UNKNOWN_DEVICE: Activity detected from an unfamiliar device.

2. [LOGIN] LOG105 | Customer: CUST001 | Risk: 75 | Severity: CRITICAL
   - UNUSUAL_LOCATION: Transaction from an unfamiliar location.
   - UNKNOWN_DEVICE: Activity detected from an unfamiliar device.
   - UNUSUAL_LOGIN_TIME: Login occurred outside usual login hours.

3. [TRANSACTION] TXN108 | Customer: CUST002 | Risk: 30 | Severity: MEDIUM
   - UNUSUAL_LOCATION: Transaction from an unfamiliar location.
```

---

## 14. Testing Instructions

Automated unit tests are located in the `tests/` package using Python's built-in `unittest` framework. Run the full test suite from the project root directory with verbose output:

```bash
python -m unittest tests.test_cases -v
```

To discover and run all unit test files across the repository:

```bash
python -m unittest discover -v
```

---

## 15. Limitations

- **Rule-Based Logic (Not ML):** Relies on static thresholds (e.g., `> 3x` average amount) and cannot automatically learn complex, non-linear fraud patterns.
- **No Real-Time Streaming:** Processes one event at a time through manual CLI input rather than ingesting live payment gateways or message queues (e.g., Kafka).
- **Single-User CLI:** Designed for local, single-operator terminal execution with no concurrent multi-user session handling.
- **JSON File Scalability:** Storing all records in flat JSON files requires full-file reads/writes and is unsuitable for high-volume or enterprise-scale datasets.
- **Fixed Risk Weights:** Risk weights and severity thresholds are hardcoded in Python modules rather than loaded from dynamic configuration.
- **No Authentication or Access Control:** The CLI does not enforce user login, role-based permissions, or audit trails for operators.

---

## 16. Future Enhancements

- **Machine Learning Integration:** Combine rule-based scoring with anomaly-detection models (e.g., Isolation Forest or logistic regression) to reduce false positives.
- **Database Persistence:** Migrate from JSON files to SQLite or PostgreSQL for ACID transactions, indexing, and scalable querying.
- **Web Dashboard / REST API:** Build a web interface (e.g., Flask or FastAPI) with real-time charts, case-management workflows, and alert queues.
- **Real-Time Alerts:** Integrate email, SMS, or webhook notifications whenever `HIGH` or `CRITICAL` events are detected.
- **Configurable Thresholds & Weights:** Externalize risk weights, learning-period counts, and multiplier rules into a config file or admin panel.
- **Multi-Factor Authentication (MFA):** Require step-up verification or operator authentication before approving flagged transactions or accessing sensitive logs.

---

## Disclaimer

> **This is a rule-based academic prototype developed for educational purposes. It is not a production banking security system.**
