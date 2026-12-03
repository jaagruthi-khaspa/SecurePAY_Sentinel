"""
SecurePay Sentinel - Comprehensive Test Suite

Tests all modules using Python's unittest framework.
Uses temporary test data to avoid corrupting production data files.
"""

import unittest
import os
import json
import shutil

# Save original DATA_DIR and override for tests
from utils import file_handler

# Store the original data directory
ORIGINAL_DATA_DIR = file_handler.DATA_DIR

# Create a temporary test data directory
TEST_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "test_data_temp"
)


def setup_test_data_dir():
    """Create temporary test data directory and redirect file_handler."""

    os.makedirs(TEST_DATA_DIR, exist_ok=True)
    file_handler.DATA_DIR = TEST_DATA_DIR


def teardown_test_data_dir():
    """Remove temporary test data directory and restore original."""

    file_handler.DATA_DIR = ORIGINAL_DATA_DIR

    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)


def write_test_json(filename, data):
    """Write test data to the temporary test directory."""

    file_path = os.path.join(TEST_DATA_DIR, filename)

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


# ====================================================================
# TEST 1: File Handler Tests
# ====================================================================

class TestFileHandler(unittest.TestCase):
    """Test JSON file reading, writing, and initialization."""

    def setUp(self):
        setup_test_data_dir()

    def tearDown(self):
        teardown_test_data_dir()

    def test_write_and_read_json(self):
        """Test writing and reading JSON data."""

        test_data = [{"id": "TXN001", "amount": 100}]

        result = file_handler.write_json("test_file.json", test_data)
        self.assertTrue(result)

        read_data = file_handler.read_json("test_file.json")
        self.assertEqual(read_data, test_data)

    def test_read_missing_file(self):
        """Test reading a file that does not exist."""

        result = file_handler.read_json("nonexistent.json")
        self.assertIsNone(result)

    def test_read_malformed_json(self):
        """Test reading a file with invalid JSON content."""

        file_path = os.path.join(TEST_DATA_DIR, "malformed.json")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("{invalid json content}")

        result = file_handler.read_json("malformed.json")
        self.assertIsNone(result)

    def test_initialize_json_files(self):
        """Test that initialization creates default data files."""

        file_handler.initialize_json_files()

        self.assertTrue(
            os.path.exists(
                os.path.join(TEST_DATA_DIR, "customers.json")
            )
        )

        self.assertTrue(
            os.path.exists(
                os.path.join(TEST_DATA_DIR, "transactions.json")
            )
        )

        self.assertTrue(
            os.path.exists(
                os.path.join(TEST_DATA_DIR, "login_attempts.json")
            )
        )

        # Verify default content
        customers = file_handler.read_json("customers.json")
        self.assertEqual(customers, {})

        transactions = file_handler.read_json("transactions.json")
        self.assertEqual(transactions, [])


# ====================================================================
# TEST 2: Customer Manager Tests
# ====================================================================

class TestCustomerManager(unittest.TestCase):
    """Test customer registration, retrieval, and profile updates."""

    def setUp(self):
        setup_test_data_dir()

        # Create test customer data
        self.test_customers = {
            "CUST001": {
                "average_transaction": 2000,
                "usual_locations": ["Kakinada"],
                "usual_devices": ["Mobile"],
                "usual_login_hours": [9, 10, 11, 18, 19, 20],
                "transaction_count": 50,
                "login_count": 10
            },
            "CUST002": {
                "average_transaction": 25000,
                "usual_locations": ["Hyderabad"],
                "usual_devices": ["Laptop"],
                "usual_login_hours": [8, 9, 10, 14, 15, 16],
                "transaction_count": 120,
                "login_count": 30
            }
        }

        write_test_json("customers.json", self.test_customers)
        write_test_json("transactions.json", [])
        write_test_json("login_attempts.json", [])

    def tearDown(self):
        teardown_test_data_dir()

    def test_get_existing_customer(self):
        """Test retrieving an existing customer profile."""

        from modules.customer_manager import get_customer

        customer = get_customer("CUST001")

        self.assertIsNotNone(customer)
        self.assertEqual(customer["average_transaction"], 2000)
        self.assertEqual(customer["transaction_count"], 50)

    def test_get_nonexistent_customer(self):
        """Test retrieving a customer that does not exist."""

        from modules.customer_manager import get_customer

        customer = get_customer("CUST999")
        self.assertIsNone(customer)

    def test_add_new_customer(self):
        """Test registering a new customer."""

        from modules.customer_manager import add_customer, get_customer

        result = add_customer("CUST005")
        self.assertTrue(result)

        customer = get_customer("CUST005")
        self.assertIsNotNone(customer)
        self.assertEqual(customer["transaction_count"], 0)
        self.assertEqual(customer["login_count"], 0)
        self.assertIsNone(customer["average_transaction"])
        self.assertEqual(customer["usual_locations"], [])

    def test_add_duplicate_customer(self):
        """Test that adding an existing customer fails."""

        from modules.customer_manager import add_customer

        result = add_customer("CUST001")
        self.assertFalse(result)

    def test_customer_id_normalization(self):
        """Test that customer IDs are normalized to uppercase."""

        from modules.customer_manager import get_customer

        # Should find CUST001 even with lowercase input
        customer = get_customer("cust001")
        self.assertIsNotNone(customer)
        self.assertEqual(customer["average_transaction"], 2000)

    def test_update_customer_after_transaction_running_average(self):
        """Test that the running average is calculated correctly."""

        from modules.customer_manager import (
            update_customer_after_transaction,
            get_customer
        )

        # CUST001 has average_transaction=2000, transaction_count=50
        # New transaction: amount=3000
        # Expected new average = (2000*50 + 3000) / 51 = 103000/51 = 2019.61

        transaction = {
            "transaction_id": "TXN_TEST",
            "amount": 3000,
            "location": "Kakinada",
            "device": "Mobile"
        }

        update_customer_after_transaction(
            "CUST001", transaction,
            is_suspicious_location=False,
            is_suspicious_device=False
        )

        customer = get_customer("CUST001")

        self.assertEqual(customer["transaction_count"], 51)
        self.assertAlmostEqual(
            customer["average_transaction"], 2019.61, places=2
        )

    def test_update_customer_first_transaction(self):
        """Test profile update for a customer's very first transaction."""

        from modules.customer_manager import (
            add_customer,
            update_customer_after_transaction,
            get_customer
        )

        add_customer("CUSTNEW")

        transaction = {
            "transaction_id": "TXN_FIRST",
            "amount": 5000,
            "location": "Delhi",
            "device": "Laptop"
        }

        update_customer_after_transaction(
            "CUSTNEW", transaction,
            is_suspicious_location=False,
            is_suspicious_device=False
        )

        customer = get_customer("CUSTNEW")

        self.assertEqual(customer["transaction_count"], 1)
        self.assertEqual(customer["average_transaction"], 5000)
        self.assertIn("Delhi", customer["usual_locations"])
        self.assertIn("Laptop", customer["usual_devices"])

    def test_suspicious_location_not_added(self):
        """Test that suspicious locations are NOT added to trusted list."""

        from modules.customer_manager import (
            update_customer_after_transaction,
            get_customer
        )

        transaction = {
            "transaction_id": "TXN_SUS",
            "amount": 50000,
            "location": "Lagos",
            "device": "Mobile"
        }

        update_customer_after_transaction(
            "CUST001", transaction,
            is_suspicious_location=True,
            is_suspicious_device=False
        )

        customer = get_customer("CUST001")

        # Lagos should NOT be in usual_locations
        normalized_locations = [
            loc.lower() for loc in customer["usual_locations"]
        ]
        self.assertNotIn("lagos", normalized_locations)

    def test_update_customer_after_login(self):
        """Test profile update after a login attempt."""

        from modules.customer_manager import (
            update_customer_after_login,
            get_customer
        )

        login = {
            "login_id": "LOG_TEST",
            "location": "Kakinada",
            "device": "Mobile",
            "login_hour": 10
        }

        update_customer_after_login(
            "CUST001", login,
            is_suspicious_location=False,
            is_suspicious_device=False,
            is_suspicious_hour=False
        )

        customer = get_customer("CUST001")
        self.assertEqual(customer["login_count"], 11)


# ====================================================================
# TEST 3: Behaviour Analyzer Tests
# ====================================================================

class TestBehaviourAnalyzer(unittest.TestCase):
    """Test behavioural analysis for transactions and logins."""

    def setUp(self):
        setup_test_data_dir()

        self.test_customers = {
            "CUST001": {
                "average_transaction": 2000,
                "usual_locations": ["Kakinada"],
                "usual_devices": ["Mobile"],
                "usual_login_hours": [9, 10, 11, 18, 19, 20],
                "transaction_count": 50,
                "login_count": 10
            },
            "CUSTNEW": {
                "average_transaction": None,
                "usual_locations": [],
                "usual_devices": [],
                "usual_login_hours": [],
                "transaction_count": 2,
                "login_count": 1
            }
        }

        write_test_json("customers.json", self.test_customers)

    def tearDown(self):
        teardown_test_data_dir()

    def test_normal_transaction(self):
        """Test that a normal transaction produces no flags."""

        from modules.behaviour_analyzer import analyze_transaction

        transaction = {
            "amount": 1500,
            "location": "Kakinada",
            "device": "Mobile"
        }

        result = analyze_transaction("CUST001", transaction)

        self.assertTrue(result["customer_found"])
        self.assertTrue(result["sufficient_history"])
        self.assertEqual(len(result["unusual_activities"]), 0)

    def test_suspicious_transaction(self):
        """Test that a suspicious transaction flags all anomalies."""

        from modules.behaviour_analyzer import analyze_transaction

        transaction = {
            "amount": 25000,
            "location": "Mumbai",
            "device": "Unknown"
        }

        result = analyze_transaction("CUST001", transaction)

        self.assertTrue(result["customer_found"])
        self.assertTrue(result["sufficient_history"])

        activity_types = [
            a["type"] for a in result["unusual_activities"]
        ]

        self.assertIn("HIGH_TRANSACTION_AMOUNT", activity_types)
        self.assertIn("UNUSUAL_LOCATION", activity_types)
        self.assertIn("UNKNOWN_DEVICE", activity_types)

    def test_high_transaction_amount(self):
        """Test detection of unusually high transaction amount."""

        from modules.behaviour_analyzer import check_transaction_amount

        profile = {"average_transaction": 2000}

        # Amount > 3x average (6001 > 6000)
        result = check_transaction_amount(6001, profile)

        self.assertIsNotNone(result)
        self.assertEqual(result["type"], "HIGH_TRANSACTION_AMOUNT")

    def test_normal_transaction_amount(self):
        """Test that normal amounts are not flagged."""

        from modules.behaviour_analyzer import check_transaction_amount

        profile = {"average_transaction": 2000}

        # Amount <= 3x average
        result = check_transaction_amount(5000, profile)
        self.assertIsNone(result)

    def test_unusual_location(self):
        """Test detection of unusual location."""

        from modules.behaviour_analyzer import check_location

        profile = {"usual_locations": ["Kakinada"]}

        result = check_location("Mumbai", profile)

        self.assertIsNotNone(result)
        self.assertEqual(result["type"], "UNUSUAL_LOCATION")

    def test_location_case_insensitive(self):
        """Test that location comparison is case-insensitive."""

        from modules.behaviour_analyzer import check_location

        profile = {"usual_locations": ["Kakinada"]}

        # Different cases should still match
        result = check_location("kakinada", profile)
        self.assertIsNone(result)

        result = check_location("KAKINADA", profile)
        self.assertIsNone(result)

    def test_unknown_device(self):
        """Test detection of unknown device."""

        from modules.behaviour_analyzer import check_device

        profile = {"usual_devices": ["Mobile"]}

        result = check_device("Unknown", profile)

        self.assertIsNotNone(result)
        self.assertEqual(result["type"], "UNKNOWN_DEVICE")

    def test_device_case_insensitive(self):
        """Test that device comparison is case-insensitive."""

        from modules.behaviour_analyzer import check_device

        profile = {"usual_devices": ["Mobile"]}

        result = check_device("mobile", profile)
        self.assertIsNone(result)

        result = check_device("MOBILE", profile)
        self.assertIsNone(result)

    def test_normal_login(self):
        """Test that a normal login produces no flags."""

        from modules.behaviour_analyzer import analyze_login

        login = {
            "location": "Kakinada",
            "device": "Mobile",
            "login_hour": 10
        }

        result = analyze_login("CUST001", login)

        self.assertTrue(result["customer_found"])
        self.assertTrue(result["sufficient_history"])
        self.assertEqual(len(result["unusual_activities"]), 0)

    def test_suspicious_login(self):
        """Test that a suspicious login flags all anomalies."""

        from modules.behaviour_analyzer import analyze_login

        login = {
            "location": "Delhi",
            "device": "Unknown",
            "login_hour": 2
        }

        result = analyze_login("CUST001", login)

        self.assertTrue(result["customer_found"])
        self.assertTrue(result["sufficient_history"])

        activity_types = [
            a["type"] for a in result["unusual_activities"]
        ]

        self.assertIn("UNUSUAL_LOCATION", activity_types)
        self.assertIn("UNKNOWN_DEVICE", activity_types)
        self.assertIn("UNUSUAL_LOGIN_TIME", activity_types)

    def test_unusual_login_time(self):
        """Test detection of unusual login hour."""

        from modules.behaviour_analyzer import check_login_hour

        profile = {"usual_login_hours": [9, 10, 11, 18, 19, 20]}

        result = check_login_hour(2, profile)

        self.assertIsNotNone(result)
        self.assertEqual(result["type"], "UNUSUAL_LOGIN_TIME")

    def test_unknown_customer(self):
        """Test analysis for a non-existent customer."""

        from modules.behaviour_analyzer import analyze_transaction

        transaction = {
            "amount": 1000,
            "location": "Kakinada",
            "device": "Mobile"
        }

        result = analyze_transaction("CUST999", transaction)

        self.assertFalse(result["customer_found"])
        self.assertFalse(result["sufficient_history"])

    def test_insufficient_history(self):
        """Test that new customers with < 5 transactions are UNASSESSED."""

        from modules.behaviour_analyzer import analyze_transaction

        transaction = {
            "amount": 100000,
            "location": "Mumbai",
            "device": "Unknown"
        }

        result = analyze_transaction("CUSTNEW", transaction)

        self.assertTrue(result["customer_found"])
        self.assertFalse(result["sufficient_history"])
        self.assertEqual(len(result["unusual_activities"]), 0)

    def test_insufficient_login_history(self):
        """Test that new customers with < 5 logins are UNASSESSED."""

        from modules.behaviour_analyzer import analyze_login

        login = {
            "location": "Mumbai",
            "device": "Unknown",
            "login_hour": 3
        }

        result = analyze_login("CUSTNEW", login)

        self.assertTrue(result["customer_found"])
        self.assertFalse(result["sufficient_history"])


# ====================================================================
# TEST 4: Risk Calculator Tests
# ====================================================================

class TestRiskCalculator(unittest.TestCase):
    """Test risk score calculation."""

    def test_zero_risk_for_normal_transaction(self):
        """Test that a clean analysis produces zero risk."""

        from modules.risk_calculator import calculate_risk_score

        analysis = {
            "customer_found": True,
            "sufficient_history": True,
            "unusual_activities": []
        }

        result = calculate_risk_score(analysis)

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["status"], "ANALYZED")

    def test_full_risk_calculation(self):
        """Test risk calculation with multiple suspicious activities."""

        from modules.risk_calculator import calculate_risk_score

        analysis = {
            "customer_found": True,
            "sufficient_history": True,
            "unusual_activities": [
                {
                    "type": "HIGH_TRANSACTION_AMOUNT",
                    "message": "High amount."
                },
                {
                    "type": "UNUSUAL_LOCATION",
                    "message": "Unusual location."
                },
                {
                    "type": "UNKNOWN_DEVICE",
                    "message": "Unknown device."
                }
            ]
        }

        result = calculate_risk_score(analysis)

        # 40 + 30 + 20 = 90
        self.assertEqual(result["risk_score"], 90)
        self.assertEqual(result["status"], "ANALYZED")
        self.assertEqual(len(result["reasons"]), 3)

    def test_max_risk_score_capped_at_100(self):
        """Test that total risk score does not exceed 100."""

        from modules.risk_calculator import calculate_risk_score

        analysis = {
            "customer_found": True,
            "sufficient_history": True,
            "unusual_activities": [
                {"type": "HIGH_TRANSACTION_AMOUNT", "message": "High."},
                {"type": "UNUSUAL_LOCATION", "message": "Unusual."},
                {"type": "UNKNOWN_DEVICE", "message": "Unknown."},
                {"type": "UNUSUAL_LOGIN_TIME", "message": "Unusual."}
            ]
        }

        result = calculate_risk_score(analysis)

        # 40 + 30 + 20 + 25 = 115, capped at 100
        self.assertEqual(result["risk_score"], 100)

    def test_insufficient_history_status(self):
        """Test that insufficient history returns zero risk."""

        from modules.risk_calculator import calculate_risk_score

        analysis = {
            "customer_found": True,
            "sufficient_history": False,
            "unusual_activities": []
        }

        result = calculate_risk_score(analysis)

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["status"], "INSUFFICIENT_HISTORY")

    def test_unknown_customer_status(self):
        """Test that unknown customer returns zero risk."""

        from modules.risk_calculator import calculate_risk_score

        analysis = {
            "customer_found": False,
            "sufficient_history": False,
            "unusual_activities": []
        }

        result = calculate_risk_score(analysis)

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["status"], "UNKNOWN_CUSTOMER")


# ====================================================================
# TEST 5: Severity Classifier Tests
# ====================================================================

class TestSeverityClassifier(unittest.TestCase):
    """Test severity classification based on risk scores."""

    def test_low_severity(self):
        """Test LOW severity for scores 0-24."""

        from modules.severity_classifier import classify_severity

        result = classify_severity(
            {"risk_score": 20, "status": "ANALYZED"}
        )

        self.assertEqual(result["severity"], "LOW")

    def test_medium_severity(self):
        """Test MEDIUM severity for scores 25-49."""

        from modules.severity_classifier import classify_severity

        result = classify_severity(
            {"risk_score": 35, "status": "ANALYZED"}
        )

        self.assertEqual(result["severity"], "MEDIUM")

    def test_high_severity(self):
        """Test HIGH severity for scores 50-74."""

        from modules.severity_classifier import classify_severity

        result = classify_severity(
            {"risk_score": 60, "status": "ANALYZED"}
        )

        self.assertEqual(result["severity"], "HIGH")

    def test_critical_severity(self):
        """Test CRITICAL severity for scores 75-100."""

        from modules.severity_classifier import classify_severity

        result = classify_severity(
            {"risk_score": 90, "status": "ANALYZED"}
        )

        self.assertEqual(result["severity"], "CRITICAL")

    def test_unassessed_severity(self):
        """Test UNASSESSED for insufficient history."""

        from modules.severity_classifier import classify_severity

        result = classify_severity(
            {"risk_score": 0, "status": "INSUFFICIENT_HISTORY"}
        )

        self.assertEqual(result["severity"], "UNASSESSED")

    def test_boundary_scores(self):
        """Test classification at exact boundary values."""

        from modules.severity_classifier import classify_severity

        # Score 0 -> LOW
        r0 = classify_severity(
            {"risk_score": 0, "status": "ANALYZED"}
        )
        self.assertEqual(r0["severity"], "LOW")

        # Score 24 -> LOW
        r24 = classify_severity(
            {"risk_score": 24, "status": "ANALYZED"}
        )
        self.assertEqual(r24["severity"], "LOW")

        # Score 25 -> MEDIUM
        r25 = classify_severity(
            {"risk_score": 25, "status": "ANALYZED"}
        )
        self.assertEqual(r25["severity"], "MEDIUM")

        # Score 49 -> MEDIUM
        r49 = classify_severity(
            {"risk_score": 49, "status": "ANALYZED"}
        )
        self.assertEqual(r49["severity"], "MEDIUM")

        # Score 50 -> HIGH
        r50 = classify_severity(
            {"risk_score": 50, "status": "ANALYZED"}
        )
        self.assertEqual(r50["severity"], "HIGH")

        # Score 74 -> HIGH
        r74 = classify_severity(
            {"risk_score": 74, "status": "ANALYZED"}
        )
        self.assertEqual(r74["severity"], "HIGH")

        # Score 75 -> CRITICAL
        r75 = classify_severity(
            {"risk_score": 75, "status": "ANALYZED"}
        )
        self.assertEqual(r75["severity"], "CRITICAL")

        # Score 100 -> CRITICAL
        r100 = classify_severity(
            {"risk_score": 100, "status": "ANALYZED"}
        )
        self.assertEqual(r100["severity"], "CRITICAL")


# ====================================================================
# TEST 6: Transaction Processor Tests
# ====================================================================

class TestTransactionProcessor(unittest.TestCase):
    """Test end-to-end transaction processing pipeline."""

    def setUp(self):
        setup_test_data_dir()

        self.test_customers = {
            "CUST001": {
                "average_transaction": 2000,
                "usual_locations": ["Kakinada"],
                "usual_devices": ["Mobile"],
                "usual_login_hours": [9, 10, 11, 18, 19, 20],
                "transaction_count": 50,
                "login_count": 10
            },
            "CUSTNEW": {
                "average_transaction": None,
                "usual_locations": [],
                "usual_devices": [],
                "usual_login_hours": [],
                "transaction_count": 0,
                "login_count": 0
            }
        }

        write_test_json("customers.json", self.test_customers)
        write_test_json("transactions.json", [])
        write_test_json("login_attempts.json", [])

    def tearDown(self):
        teardown_test_data_dir()

    def test_normal_transaction(self):
        """Test processing a normal transaction."""

        from modules.transaction_processor import process_transaction

        transaction = {
            "transaction_id": "TXN_TEST_01",
            "customer_id": "CUST001",
            "amount": 1500,
            "location": "Kakinada",
            "device": "Mobile"
        }

        result = process_transaction(transaction)

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["severity"], "LOW")
        self.assertEqual(result["status"], "ANALYZED")

    def test_suspicious_transaction(self):
        """Test processing a suspicious transaction."""

        from modules.transaction_processor import process_transaction

        transaction = {
            "transaction_id": "TXN_TEST_02",
            "customer_id": "CUST001",
            "amount": 25000,
            "location": "Mumbai",
            "device": "Unknown"
        }

        result = process_transaction(transaction)

        self.assertEqual(result["risk_score"], 90)
        self.assertEqual(result["severity"], "CRITICAL")
        self.assertEqual(result["status"], "ANALYZED")

    def test_duplicate_transaction_id(self):
        """Test that duplicate transaction IDs are rejected."""

        from modules.transaction_processor import process_transaction

        transaction = {
            "transaction_id": "TXN_DUP",
            "customer_id": "CUST001",
            "amount": 1000,
            "location": "Kakinada",
            "device": "Mobile"
        }

        # First processing should succeed
        result1 = process_transaction(transaction)
        self.assertNotEqual(result1["status"], "DUPLICATE_REJECTED")

        # Second processing should be rejected
        result2 = process_transaction(transaction)
        self.assertEqual(result2["status"], "DUPLICATE_REJECTED")

    def test_new_customer_insufficient_history(self):
        """Test transaction for new customer with no history."""

        from modules.transaction_processor import process_transaction

        transaction = {
            "transaction_id": "TXN_NEW",
            "customer_id": "CUSTNEW",
            "amount": 2000,
            "location": "Hyderabad",
            "device": "Mobile"
        }

        result = process_transaction(transaction)

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["severity"], "UNASSESSED")
        self.assertEqual(result["status"], "INSUFFICIENT_HISTORY")

    def test_unknown_customer_transaction(self):
        """Test transaction for a non-existent customer."""

        from modules.transaction_processor import process_transaction

        transaction = {
            "transaction_id": "TXN_UNKNOWN",
            "customer_id": "CUST999",
            "amount": 1000,
            "location": "Delhi",
            "device": "Mobile"
        }

        result = process_transaction(transaction)

        self.assertEqual(result["status"], "UNKNOWN_CUSTOMER")

    def test_transaction_stored_in_json(self):
        """Test that processed transactions are saved to JSON."""

        from modules.transaction_processor import process_transaction

        transaction = {
            "transaction_id": "TXN_SAVE",
            "customer_id": "CUST001",
            "amount": 1500,
            "location": "Kakinada",
            "device": "Mobile"
        }

        process_transaction(transaction)

        transactions = file_handler.read_json("transactions.json")

        self.assertEqual(len(transactions), 1)
        self.assertEqual(
            transactions[0]["transaction_id"], "TXN_SAVE"
        )

    def test_customer_profile_updated_after_transaction(self):
        """Test that customer profile is updated after transaction."""

        from modules.transaction_processor import process_transaction
        from modules.customer_manager import get_customer

        transaction = {
            "transaction_id": "TXN_UPDATE",
            "customer_id": "CUSTNEW",
            "amount": 5000,
            "location": "Delhi",
            "device": "Laptop"
        }

        process_transaction(transaction)

        customer = get_customer("CUSTNEW")

        self.assertEqual(customer["transaction_count"], 1)
        self.assertEqual(customer["average_transaction"], 5000)


# ====================================================================
# TEST 7: Login Processor Tests
# ====================================================================

class TestLoginProcessor(unittest.TestCase):
    """Test end-to-end login processing pipeline."""

    def setUp(self):
        setup_test_data_dir()

        self.test_customers = {
            "CUST001": {
                "average_transaction": 2000,
                "usual_locations": ["Kakinada"],
                "usual_devices": ["Mobile"],
                "usual_login_hours": [9, 10, 11, 18, 19, 20],
                "transaction_count": 50,
                "login_count": 10
            },
            "CUSTNEW": {
                "average_transaction": None,
                "usual_locations": [],
                "usual_devices": [],
                "usual_login_hours": [],
                "transaction_count": 0,
                "login_count": 0
            }
        }

        write_test_json("customers.json", self.test_customers)
        write_test_json("transactions.json", [])
        write_test_json("login_attempts.json", [])

    def tearDown(self):
        teardown_test_data_dir()

    def test_normal_login(self):
        """Test processing a normal login attempt."""

        from modules.login_processor import process_login

        login = {
            "login_id": "LOG_TEST_01",
            "customer_id": "CUST001",
            "location": "Kakinada",
            "device": "Mobile",
            "login_hour": 10
        }

        result = process_login(login)

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["severity"], "LOW")
        self.assertEqual(result["status"], "ANALYZED")

    def test_suspicious_login(self):
        """Test processing a suspicious login attempt."""

        from modules.login_processor import process_login

        login = {
            "login_id": "LOG_TEST_02",
            "customer_id": "CUST001",
            "location": "Delhi",
            "device": "Unknown",
            "login_hour": 2
        }

        result = process_login(login)

        # UNUSUAL_LOCATION(30) + UNKNOWN_DEVICE(20) + UNUSUAL_LOGIN_TIME(25) = 75
        self.assertEqual(result["risk_score"], 75)
        self.assertEqual(result["severity"], "CRITICAL")

    def test_duplicate_login_id(self):
        """Test that duplicate login IDs are rejected."""

        from modules.login_processor import process_login

        login = {
            "login_id": "LOG_DUP",
            "customer_id": "CUST001",
            "location": "Kakinada",
            "device": "Mobile",
            "login_hour": 10
        }

        # First processing should succeed
        result1 = process_login(login)
        self.assertNotEqual(result1["status"], "DUPLICATE_REJECTED")

        # Second processing should be rejected
        result2 = process_login(login)
        self.assertEqual(result2["status"], "DUPLICATE_REJECTED")

    def test_login_stored_in_json(self):
        """Test that processed logins are saved to JSON."""

        from modules.login_processor import process_login

        login = {
            "login_id": "LOG_SAVE",
            "customer_id": "CUST001",
            "location": "Kakinada",
            "device": "Mobile",
            "login_hour": 10
        }

        process_login(login)

        logins = file_handler.read_json("login_attempts.json")

        self.assertEqual(len(logins), 1)
        self.assertEqual(logins[0]["login_id"], "LOG_SAVE")

    def test_new_customer_insufficient_login_history(self):
        """Test login for new customer with insufficient history."""

        from modules.login_processor import process_login

        login = {
            "login_id": "LOG_NEW",
            "customer_id": "CUSTNEW",
            "location": "Delhi",
            "device": "Unknown",
            "login_hour": 3
        }

        result = process_login(login)

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["severity"], "UNASSESSED")
        self.assertEqual(result["status"], "INSUFFICIENT_HISTORY")

    def test_unknown_customer_login(self):
        """Test login for a non-existent customer."""

        from modules.login_processor import process_login

        login = {
            "login_id": "LOG_UNKNOWN",
            "customer_id": "CUST999",
            "location": "Delhi",
            "device": "Mobile",
            "login_hour": 10
        }

        result = process_login(login)

        self.assertEqual(result["status"], "UNKNOWN_CUSTOMER")

    def test_customer_profile_updated_after_login(self):
        """Test that login_count increments after login."""

        from modules.login_processor import process_login
        from modules.customer_manager import get_customer

        login = {
            "login_id": "LOG_UPDATE",
            "customer_id": "CUST001",
            "location": "Kakinada",
            "device": "Mobile",
            "login_hour": 10
        }

        process_login(login)

        customer = get_customer("CUST001")
        self.assertEqual(customer["login_count"], 11)


# ====================================================================
# TEST 8: Activity Ranker Tests
# ====================================================================

class TestActivityRanker(unittest.TestCase):
    """Test activity ranking using Bubble Sort."""

    def test_bubble_sort_ranking(self):
        """Test that activities are sorted highest risk first."""

        from modules.activity_ranker import rank_activities

        activities = [
            {
                "transaction_id": "TXN_A",
                "risk_score": 20,
                "severity": "LOW",
                "status": "ANALYZED"
            },
            {
                "transaction_id": "TXN_B",
                "risk_score": 90,
                "severity": "CRITICAL",
                "status": "ANALYZED"
            },
            {
                "transaction_id": "TXN_C",
                "risk_score": 60,
                "severity": "HIGH",
                "status": "ANALYZED"
            }
        ]

        ranked = rank_activities(activities)

        self.assertEqual(len(ranked), 3)
        self.assertEqual(ranked[0]["risk_score"], 90)
        self.assertEqual(ranked[1]["risk_score"], 60)
        self.assertEqual(ranked[2]["risk_score"], 20)

    def test_exclude_unassessed(self):
        """Test that UNASSESSED activities are excluded."""

        from modules.activity_ranker import rank_activities

        activities = [
            {
                "transaction_id": "TXN_A",
                "risk_score": 50,
                "severity": "HIGH",
                "status": "ANALYZED"
            },
            {
                "transaction_id": "TXN_B",
                "risk_score": 0,
                "severity": "UNASSESSED",
                "status": "INSUFFICIENT_HISTORY"
            }
        ]

        ranked = rank_activities(activities)

        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0]["transaction_id"], "TXN_A")

    def test_exclude_zero_risk(self):
        """Test that zero-risk activities are excluded."""

        from modules.activity_ranker import rank_activities

        activities = [
            {
                "transaction_id": "TXN_A",
                "risk_score": 0,
                "severity": "LOW",
                "status": "ANALYZED"
            }
        ]

        ranked = rank_activities(activities)
        self.assertEqual(len(ranked), 0)

    def test_mixed_transactions_and_logins(self):
        """Test ranking with both transactions and login attempts."""

        from modules.activity_ranker import rank_activities

        activities = [
            {
                "transaction_id": "TXN_A",
                "activity_type": "TRANSACTION",
                "risk_score": 40,
                "severity": "MEDIUM",
                "status": "ANALYZED"
            },
            {
                "login_id": "LOG_A",
                "activity_type": "LOGIN",
                "risk_score": 75,
                "severity": "CRITICAL",
                "status": "ANALYZED"
            },
            {
                "transaction_id": "TXN_B",
                "activity_type": "TRANSACTION",
                "risk_score": 90,
                "severity": "CRITICAL",
                "status": "ANALYZED"
            }
        ]

        ranked = rank_activities(activities)

        self.assertEqual(len(ranked), 3)
        self.assertEqual(ranked[0]["risk_score"], 90)
        self.assertEqual(ranked[1]["risk_score"], 75)
        self.assertEqual(ranked[2]["risk_score"], 40)

    def test_empty_activities_list(self):
        """Test ranking with an empty list."""

        from modules.activity_ranker import rank_activities

        ranked = rank_activities([])
        self.assertEqual(len(ranked), 0)

    def test_get_activity_id(self):
        """Test get_activity_id helper function."""

        from modules.activity_ranker import get_activity_id

        self.assertEqual(
            get_activity_id({"transaction_id": "TXN001"}),
            "TXN001"
        )

        self.assertEqual(
            get_activity_id({"login_id": "LOG001"}),
            "LOG001"
        )

        self.assertEqual(
            get_activity_id({"some_field": "value"}),
            "UNKNOWN"
        )


# ====================================================================
# TEST 9: Validation, Normalization & Edge Cases
# ====================================================================

class TestValidationAndEdgeCases(unittest.TestCase):
    """Test input validation, onboarding transition, and error protection."""

    def setUp(self):
        setup_test_data_dir()

        self.test_customers = {
            "CUST001": {
                "average_transaction": 2000,
                "usual_locations": ["Kakinada"],
                "usual_devices": ["Mobile"],
                "usual_login_hours": [9, 10, 11, 18, 19, 20],
                "transaction_count": 50,
                "login_count": 10
            },
            "CUSTNEW": {
                "average_transaction": None,
                "usual_locations": [],
                "usual_devices": [],
                "usual_login_hours": [],
                "transaction_count": 0,
                "login_count": 0
            }
        }

        write_test_json("customers.json", self.test_customers)
        write_test_json("transactions.json", [])
        write_test_json("login_attempts.json", [])

    def tearDown(self):
        teardown_test_data_dir()

    def test_invalid_transaction_amounts(self):
        """Test zero, negative, non-numeric, NaN, and bool transaction amounts."""

        from modules.transaction_processor import process_transaction

        invalid_amounts = [0, -500, "abc", float("nan"), float("inf"), True, None]

        for index, bad_amount in enumerate(invalid_amounts):
            result = process_transaction({
                "transaction_id": f"TXN_BAD_AMT_{index}",
                "customer_id": "CUST001",
                "amount": bad_amount,
                "location": "Kakinada",
                "device": "Mobile"
            })
            self.assertEqual(result["status"], "INVALID_INPUT")

        # Ensure none of the invalid transactions were saved
        self.assertEqual(file_handler.read_json("transactions.json"), [])

    def test_invalid_login_hours(self):
        """Test out-of-range, float, non-numeric, and bool login hours."""

        from modules.login_processor import process_login

        invalid_hours = [-1, 24, 10.5, "abc", "12.5", False, None]

        for index, bad_hour in enumerate(invalid_hours):
            result = process_login({
                "login_id": f"LOG_BAD_HR_{index}",
                "customer_id": "CUST001",
                "location": "Kakinada",
                "device": "Mobile",
                "login_hour": bad_hour
            })
            self.assertEqual(result["status"], "INVALID_INPUT")

        self.assertEqual(file_handler.read_json("login_attempts.json"), [])

    def test_empty_required_fields_rejected(self):
        """Test empty transaction_id, login_id, customer_id, location, and device."""

        from modules.transaction_processor import process_transaction
        from modules.login_processor import process_login

        res_empty_txn = process_transaction({
            "transaction_id": "   ",
            "customer_id": "CUST001",
            "amount": 500,
            "location": "Kakinada",
            "device": "Mobile"
        })
        self.assertEqual(res_empty_txn["status"], "INVALID_INPUT")

        res_empty_cust = process_transaction({
            "transaction_id": "TXN_EMPTY_C",
            "customer_id": "",
            "amount": 500,
            "location": "Kakinada",
            "device": "Mobile"
        })
        self.assertEqual(res_empty_cust["status"], "INVALID_INPUT")

        res_empty_loc = process_login({
            "login_id": "LOG_EMPTY_L",
            "customer_id": "CUST001",
            "location": "  ",
            "device": "Mobile",
            "login_hour": 10
        })
        self.assertEqual(res_empty_loc["status"], "INVALID_INPUT")

        res_empty_dev = process_login({
            "login_id": "LOG_EMPTY_D",
            "customer_id": "CUST001",
            "location": "Kakinada",
            "device": "",
            "login_hour": 10
        })
        self.assertEqual(res_empty_dev["status"], "INVALID_INPUT")

    def test_input_normalization_and_id_preservation(self):
        """Test text normalization while preserving custom transaction ID case."""

        from modules.transaction_processor import process_transaction

        result = process_transaction({
            "transaction_id": "  TxN_CustomCase  ",
            "customer_id": "  cust001  ",
            "amount": 1500,
            "location": "  kakinada ",
            "device": " MOBILE "
        })

        self.assertEqual(result["transaction_id"], "TxN_CustomCase")
        self.assertEqual(result["customer_id"], "CUST001")
        self.assertEqual(result["location"], "Kakinada")
        self.assertEqual(result["device"], "Mobile")
        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["severity"], "LOW")

    def test_suspicious_transaction_does_not_corrupt_profile(self):
        """Test that suspicious amounts, locations, and devices are not trusted."""

        from modules.transaction_processor import process_transaction
        from modules.customer_manager import get_customer

        result = process_transaction({
            "transaction_id": "TXN_POISON",
            "customer_id": "CUST001",
            "amount": 50000,
            "location": "Mumbai",
            "device": "Unknown"
        })

        self.assertEqual(result["risk_score"], 90)
        self.assertEqual(result["severity"], "CRITICAL")

        customer = get_customer("CUST001")
        self.assertEqual(customer["average_transaction"], 2000)
        self.assertNotIn("Mumbai", customer["usual_locations"])
        self.assertNotIn("Unknown", customer["usual_devices"])

    def test_five_transaction_learning_period_transition(self):
        """Test first 5 transactions are UNASSESSED and 6th is ANALYZED."""

        from modules.transaction_processor import process_transaction
        from modules.customer_manager import get_customer

        # First 5 transactions: learning period
        for i in range(1, 6):
            res = process_transaction({
                "transaction_id": f"TXN_LEARN_{i}",
                "customer_id": "CUSTNEW",
                "amount": 1000,
                "location": "Hyderabad",
                "device": "Laptop"
            })
            self.assertEqual(res["status"], "INSUFFICIENT_HISTORY")
            self.assertEqual(res["severity"], "UNASSESSED")

        profile = get_customer("CUSTNEW")
        self.assertEqual(profile["transaction_count"], 5)
        self.assertEqual(profile["average_transaction"], 1000)
        self.assertIn("Hyderabad", profile["usual_locations"])
        self.assertIn("Laptop", profile["usual_devices"])

        # 6th transaction: sufficient history -> full analysis detects anomaly
        res6 = process_transaction({
            "transaction_id": "TXN_ANALYZE_6",
            "customer_id": "CUSTNEW",
            "amount": 10000,
            "location": "Delhi",
            "device": "Unknown"
        })
        self.assertEqual(res6["status"], "ANALYZED")
        self.assertEqual(res6["risk_score"], 90)
        self.assertEqual(res6["severity"], "CRITICAL")

    def test_five_login_learning_period_transition(self):
        """Test first 5 logins are UNASSESSED and 6th is ANALYZED."""

        from modules.login_processor import process_login

        for i in range(1, 6):
            res = process_login({
                "login_id": f"LOG_LEARN_{i}",
                "customer_id": "CUSTNEW",
                "location": "Hyderabad",
                "device": "Laptop",
                "login_hour": 10
            })
            self.assertEqual(res["status"], "INSUFFICIENT_HISTORY")
            self.assertEqual(res["severity"], "UNASSESSED")

        res6 = process_login({
            "login_id": "LOG_ANALYZE_6",
            "customer_id": "CUSTNEW",
            "location": "Delhi",
            "device": "Unknown",
            "login_hour": 2
        })
        self.assertEqual(res6["status"], "ANALYZED")
        self.assertEqual(res6["risk_score"], 75)
        self.assertEqual(res6["severity"], "CRITICAL")

    def test_two_arg_update_customer_after_transaction(self):
        """Test calling update_customer_after_transaction(customer_id, txn) with 2 args."""

        from modules.customer_manager import (
            update_customer_after_transaction,
            get_customer
        )

        success = update_customer_after_transaction(
            "CUST001",
            {
                "transaction_id": "TXN_2ARG",
                "amount": 3000,
                "location": "Kakinada",
                "device": "Mobile"
            }
        )
        self.assertTrue(success)
        customer = get_customer("CUST001")
        self.assertEqual(customer["transaction_count"], 51)

    def test_find_existing_duplicates_without_modifying_records(self):
        """Test detecting pre-existing duplicate IDs while preserving data."""

        from modules.transaction_processor import (
            find_duplicate_transactions,
            process_transaction
        )

        existing = [
            {"transaction_id": "TXN103", "customer_id": "CUST003", "amount": 100},
            {"transaction_id": "TXN103", "customer_id": "CUST004", "amount": 200}
        ]
        write_test_json("transactions.json", existing)

        dups = find_duplicate_transactions()
        self.assertEqual(dups, ["TXN103"])

        # Case-insensitive duplicate submission is still rejected
        res = process_transaction({
            "transaction_id": "txn103",
            "customer_id": "CUST001",
            "amount": 500,
            "location": "Kakinada",
            "device": "Mobile"
        })
        self.assertEqual(res["status"], "DUPLICATE_REJECTED")
        # Existing 2 records remain untouched
        self.assertEqual(len(file_handler.read_json("transactions.json")), 2)

    def test_corrupted_json_not_overwritten(self):
        """Test that malformed transactions.json aborts safely without data loss."""

        from modules.transaction_processor import process_transaction

        bad_path = os.path.join(TEST_DATA_DIR, "transactions.json")
        raw_corrupt = "{corrupted_json_data"
        with open(bad_path, "w", encoding="utf-8") as f:
            f.write(raw_corrupt)

        res = process_transaction({
            "transaction_id": "TXN_SAFE",
            "customer_id": "CUST001",
            "amount": 1000,
            "location": "Kakinada",
            "device": "Mobile"
        })
        self.assertEqual(res["status"], "STORAGE_ERROR")

        # File contents were NOT overwritten
        with open(bad_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw_corrupt)


# ====================================================================
# Run all tests
# ====================================================================

if __name__ == "__main__":
    unittest.main()
