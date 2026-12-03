"""
SecurePay Sentinel - Web API tests

Checks that the web UI layer (modules/web_api.py) drives the existing
modules correctly. Uses a temporary data directory so real data is untouched.
"""

import json
import os
import shutil
import tempfile
import unittest

from utils import file_handler
from modules import web_api


ORIGINAL_DATA_DIR = file_handler.DATA_DIR


def profile(avg, locations, devices, hours, txn_count, login_count):
    return {
        "average_transaction": avg,
        "usual_locations": locations,
        "usual_devices": devices,
        "usual_login_hours": hours,
        "transaction_count": txn_count,
        "login_count": login_count
    }


class TestWebApi(unittest.TestCase):

    def setUp(self):
        self.data_dir = tempfile.mkdtemp()
        file_handler.DATA_DIR = self.data_dir
        self.write("customers.json", {
            "C1": profile(2000, ["Vizag"], ["Mobile"], [9], 10, 10),
            "C2": profile(None, [], [], [], 0, 0)
        })
        self.write("transactions.json", [])
        self.write("login_attempts.json", [])

    def tearDown(self):
        file_handler.DATA_DIR = ORIGINAL_DATA_DIR
        shutil.rmtree(self.data_dir)

    def write(self, name, data):
        with open(os.path.join(self.data_dir, name), "w", encoding="utf-8") as f:
            json.dump(data, f)

    def read(self, name):
        with open(os.path.join(self.data_dir, name), encoding="utf-8") as f:
            return json.load(f)

    def txn(self, txn_id, customer="C1", amount=25000,
            location="Mumbai", device="Unknown"):
        return web_api.submit("txn", {
            "transaction_id": txn_id, "customer_id": customer,
            "amount": amount, "location": location, "device": device
        })

    def test_critical_transaction(self):
        result = self.txn("T1")
        self.assertEqual(
            (result["risk_score"], result["severity"], result["id"]),
            (90, "CRITICAL", "T1")
        )

    def test_login_all_flags(self):
        result = web_api.submit("log", {
            "login_id": "L1", "customer_id": "c1", "login_hour": "3",
            "location": "Mumbai", "device": "Unknown"
        })
        self.assertEqual((result["risk_score"], result["severity"]),
                         (75, "CRITICAL"))

    def test_learning_period_unassessed(self):
        result = self.txn("T2", customer="C2", amount=500)
        self.assertEqual(
            (result["status"], result["severity"], result["risk_score"]),
            ("INSUFFICIENT_HISTORY", "UNASSESSED", 0)
        )

    def test_duplicate_rejected_with_message(self):
        self.txn("T3")
        with self.assertRaises(web_api.ApiError) as ctx:
            self.txn("t3")
        self.assertIn("duplicate", ctx.exception.message)
        self.assertEqual(len(self.read("transactions.json")), 1)

    def test_invalid_input_rejected(self):
        with self.assertRaises(web_api.ApiError):
            self.txn("T4", amount="abc")
        with self.assertRaises(web_api.ApiError):
            web_api.submit("log", {
                "login_id": "L2", "customer_id": "C1", "login_hour": "24",
                "location": "Vizag", "device": "Mobile"
            })

    def test_unknown_customer_rejected(self):
        with self.assertRaises(web_api.ApiError):
            self.txn("T5", customer="NOPE")

    def test_preview_does_not_save(self):
        before = self.read("customers.json")
        result = web_api.preview("txn", {
            "transaction_id": "T6", "customer_id": "C1", "amount": "25000",
            "location": "Mumbai", "device": "Unknown"
        })
        self.assertTrue(result["ready"])
        self.assertEqual(result["risk_score"], 90)
        self.assertEqual(self.read("transactions.json"), [])
        self.assertEqual(self.read("customers.json"), before)

    def test_preview_incomplete_input(self):
        result = web_api.preview("txn", {"customer_id": "C1"})
        self.assertFalse(result["ready"])

    def test_state_ranked_highest_first(self):
        self.txn("T7", amount=2500, location="Mumbai", device="Mobile")
        self.txn("T8")
        state = web_api.get_state()
        self.assertEqual([r["id"] for r in state["ranked"]], ["T8", "T7"])
        self.assertEqual(state["next_id"]["txn"], "TXN101")

    def test_state_tolerates_partial_records(self):
        self.write("transactions.json", [
            {"transaction_id": "OLD1", "customer_id": "C1", "amount": 10}
        ])
        record = web_api.get_state()["txn"][0]
        self.assertEqual(
            (record["id"], record["severity"], record["status"]),
            ("OLD1", "UNASSESSED", "NOT_ANALYZED")
        )

    def test_corrupted_file_reported(self):
        with open(os.path.join(self.data_dir, "transactions.json"), "w") as f:
            f.write("{not json")
        with self.assertRaises(web_api.ApiError) as ctx:
            web_api.get_state()
        self.assertEqual(ctx.exception.status, 500)

    def test_register_customer(self):
        self.assertEqual(web_api.register_customer(" c3 "), "C3")
        self.assertIn("C3", self.read("customers.json"))
        with self.assertRaises(web_api.ApiError):
            web_api.register_customer("C3")
        with self.assertRaises(web_api.ApiError):
            web_api.register_customer("  ")

    def test_next_id_skips_used(self):
        self.txn("TXN101", amount=2000, location="Vizag", device="Mobile")
        self.assertEqual(web_api.next_id("txn"), "TXN102")

    def test_load_sample_needs_known_customers(self):
        with self.assertRaises(web_api.ApiError):
            web_api.load_sample()


if __name__ == "__main__":
    unittest.main()
