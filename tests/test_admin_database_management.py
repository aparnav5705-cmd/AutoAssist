"""
Automated Test Suite for AutoAssist System Admin Removal & Database Protection.

Verifies:
1. Complete removal of System Admin / Super Admin roles from the system.
2. All legacy /admin/* endpoints return 403 Forbidden or 404 Not Found.
3. System statistics services (for low-level DB introspection) can operate safely without exposing web endpoints.
4. Database tables metadata & integrity remain intact without public or admin endpoint exposure.
"""

import unittest
from pathlib import Path

from app import create_app
from database import init_db, query_db
from seed import seed_database
from services.admin_service import (
    get_known_database_tables,
    get_all_database_tables_metadata,
    get_table_schema_metadata,
    get_table_records
)

class TestAdminDatabaseManagement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db = Path(__file__).resolve().parent.parent / "instance" / "test_autoassist.db"
        if cls.test_db.exists():
            try:
                cls.test_db.unlink()
            except PermissionError:
                pass

        cls.app = create_app("testing")
        with cls.app.app_context():
            init_db(cls.app.config["DATABASE"])
            seed_database(cls.app.config["DATABASE"], force=True)

    @classmethod
    def tearDownClass(cls):
        if cls.test_db.exists():
            try:
                cls.test_db.unlink()
            except OSError:
                pass

    def setUp(self):
        self.client = self.app.test_client()

    # =========================================================================
    # 1. SYSTEM ADMIN ENDPOINT REMOVAL (ALL /admin/* ENDPOINTS RETURN 403 / 404)
    # =========================================================================

    def test_01_admin_endpoints_disabled_unauthenticated(self):
        """Verify unauthenticated requests to legacy /admin routes are blocked (403/404)."""
        admin_endpoints = [
            "/admin/dashboard",
            "/admin/database",
            "/admin/users",
            "/admin/workshops",
            "/admin/mechanics",
            "/admin/services",
            "/admin/bookings",
            "/admin/invoices",
            "/admin/payments",
            "/admin/notifications",
            "/admin/logs"
        ]
        for ep in admin_endpoints:
            res = self.client.get(ep)
            self.assertIn(res.status_code, (403, 404), f"Endpoint {ep} should return 403 or 404")

    def test_02_admin_endpoints_disabled_customer(self):
        """Verify Customer account gets 403/404 on legacy /admin routes."""
        with self.client.session_transaction() as sess:
            sess["user_id"] = 6
            sess["user_email"] = "alex.rivera@example.com"
            sess["user_name"] = "Alex Rivera"
            sess["user_role"] = "customer"

        res = self.client.get("/admin/dashboard")
        self.assertIn(res.status_code, (403, 404))

        res_db = self.client.get("/admin/database")
        self.assertIn(res_db.status_code, (403, 404))

    def test_03_admin_endpoints_disabled_workshop_admin(self):
        """Verify Workshop Admin account gets 403/404 on legacy /admin routes."""
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["user_email"] = "marcus.apex@example.com"
            sess["user_name"] = "Marcus Vance"
            sess["user_role"] = "workshop_admin"

        res = self.client.get("/admin/dashboard")
        self.assertIn(res.status_code, (403, 404))

        res_db = self.client.get("/admin/database")
        self.assertIn(res_db.status_code, (403, 404))

    def test_04_admin_endpoints_disabled_mechanic(self):
        """Verify Mechanic account gets 403/404 on legacy /admin routes."""
        with self.client.session_transaction() as sess:
            sess["user_id"] = 4
            sess["user_email"] = "david.m@example.com"
            sess["user_name"] = "David Miller"
            sess["user_role"] = "mechanic"

        res = self.client.get("/admin/dashboard")
        self.assertIn(res.status_code, (403, 404))

        res_db = self.client.get("/admin/database")
        self.assertIn(res_db.status_code, (403, 404))

    # =========================================================================
    # 2. INTERNAL DATABASE METADATA INTEGRITY
    # =========================================================================

    def test_05_database_tables_metadata(self):
        """Verify internal metadata helper accurately inspects 24 database tables."""
        with self.app.app_context():
            tables = get_all_database_tables_metadata()
            self.assertEqual(len(tables), 24, "Database must expose exactly 24 tables.")

            for t in tables:
                self.assertIn("name", t)
                self.assertIn("record_count", t)
                self.assertIn("columns", t)
                self.assertIn("primary_keys", t)
                self.assertIn("foreign_keys", t)

    def test_06_database_security_rejection_of_invalid_tables(self):
        """Ensure security: invalid or malicious table names are strictly rejected."""
        with self.app.app_context():
            with self.assertRaises(ValueError):
                get_table_schema_metadata("malicious_table_drop;--")

            with self.assertRaises(ValueError):
                get_table_records("non_existent_table")


if __name__ == "__main__":
    unittest.main()
