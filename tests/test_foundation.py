import unittest
import sqlite3
from pathlib import Path
from app import create_app
from database import get_db, init_db, query_db, execute_db
from seed import seed_database

EXPECTED_TABLES = {
    "users",
    "workshops",
    "vehicles",
    "mechanics",
    "service_categories",
    "services",
    "bookings",
    "booking_services",
    "mechanic_assignments",
    "service_status_history",
    "vehicle_service_history",
    "invoices",
    "invoice_items",
    "payments",
    "pickup_drop_requests",
    "roadside_assistance_requests",
    "notifications",
    "feedback",
    "tyres",
    "accessories",
    "accessory_orders",
    "accessory_order_items",
    "password_reset_tokens",
    "admin_logs"
}

class TestFoundation(unittest.TestCase):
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
            seed_database(cls.app.config["DATABASE"])
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        if cls.test_db.exists():
            try:
                cls.test_db.unlink()
            except PermissionError:
                pass

    def test_database_tables_exist(self):
        """Verify all 24 required tables are created in the SQLite database."""
        with self.app.app_context():
            tables = query_db(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
            table_names = {row["name"] for row in tables}
            missing = EXPECTED_TABLES - table_names
            self.assertEqual(len(missing), 0, f"Missing tables: {missing}")
            self.assertEqual(len(table_names), 24, f"Expected 24 tables, got {len(table_names)}: {table_names}")

    def test_foreign_keys_enforced(self):
        """Verify PRAGMA foreign_keys is ON and rejects orphan foreign keys."""
        with self.app.app_context():
            conn = get_db()
            fk_status = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
            self.assertEqual(fk_status, 1, "Foreign keys are NOT enabled in SQLite")

            # Attempt to insert a vehicle with a non-existent user_id (999999)
            with self.assertRaises(sqlite3.IntegrityError):
                execute_db(
                    """INSERT INTO vehicles (user_id, brand, model, year, registration_number, fuel_type, mileage_km)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (999999, "Toyota", "Corolla", 2020, "FAKE-REG-01", "Petrol", 10000)
                )

    def test_homepage_route(self):
        """Verify that Flask starts and serves the homepage with status 200."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"AutoAssist", response.data)
        self.assertIn(b"Smart Vehicle Care Platform", response.data)
        self.assertIn(b"Book Service", response.data)

    def test_health_route(self):
        """Verify that the health check endpoint returns 200 and reports healthy."""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        json_data = response.get_json()
        self.assertEqual(json_data["status"], "healthy")
        self.assertEqual(json_data["foreign_keys"], "ENABLED")
        self.assertEqual(json_data["total_tables"], 24)

if __name__ == "__main__":
    unittest.main()
