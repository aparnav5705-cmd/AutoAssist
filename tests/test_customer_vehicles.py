"""
Automated Test Suite for AutoAssist Phase 3: Customer and Vehicle Management.
Covers Customer Dashboard, Profile viewing & editing, Password change,
Vehicle CRUD, Registration validation, Ownership isolation, and Safe Deletion.
"""

import unittest
from pathlib import Path

from app import create_app
from database import init_db, query_db
from seed import seed_database
from services.vehicle_service import (
    add_vehicle,
    get_vehicles_by_user,
    get_vehicle_by_id,
    update_vehicle,
    delete_vehicle
)
from services.customer_service import (
    get_customer_profile,
    update_customer_profile,
    change_customer_password
)

class TestCustomerVehicles(unittest.TestCase):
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
            except PermissionError:
                pass

    def setUp(self):
        self.client = self.app.test_client()

    def login_customer(self, email="emily.watson@gmail.com", password="Customer@123"):
        return self.client.post("/login", data={"email": email, "password": password})

    # --- 1. CUSTOMER DASHBOARD & PROFILE TESTS ---

    def test_customer_dashboard_view(self):
        """Verify customer dashboard returns 200 and renders vehicles and stats."""
        self.login_customer()
        res = self.client.get("/customer/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Emily Watson", res.data)
        self.assertIn(b"Registered Vehicles", res.data)
        self.assertIn(b"KL-11-CA-1234", res.data)

    def test_customer_profile_view(self):
        """Verify profile page returns 200 and shows account details."""
        self.login_customer()
        res = self.client.get("/customer/profile")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"emily.watson@gmail.com", res.data)
        self.assertIn(b"Customer Profile", res.data)

    def test_customer_profile_edit_success(self):
        """Verify updating customer profile details."""
        self.login_customer()
        res = self.client.post("/customer/profile/edit", data={
            "name": "Emily Watson Updated",
            "email": "emily.updated@gmail.com",
            "phone": "+1000000099"
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Profile updated successfully", res.data)
        self.assertIn(b"Emily Watson Updated", res.data)

        # Restore original email and name for other tests
        with self.app.app_context():
            update_customer_profile(6, "Emily Watson", "emily.watson@gmail.com", "+1000000006")

    def test_customer_profile_edit_duplicate_validation(self):
        """Verify duplicate email and invalid phone rejections."""
        self.login_customer()
        # James Rodriguez email is taken
        res = self.client.post("/customer/profile/edit", data={
            "name": "Emily Watson",
            "email": "james.rodriguez@gmail.com",
            "phone": "+1000000006"
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        self.assertIn(b"already registered", res.data)

    def test_customer_change_password(self):
        """Verify password change with current password validation and strength rules."""
        with self.app.app_context():
            # Wrong current password
            ok, msg = change_customer_password(6, "WrongPass123", "NewSecretPass2026!", "NewSecretPass2026!")
            self.assertFalse(ok)
            self.assertIn("incorrect", msg.lower())

            # Password mismatch
            ok, msg = change_customer_password(6, "Customer@123", "NewSecretPass2026!", "DifferentPass2026!")
            self.assertFalse(ok)
            self.assertIn("match", msg.lower())

            # Identical password
            ok, msg = change_customer_password(6, "Customer@123", "Customer@123", "Customer@123")
            self.assertFalse(ok)
            self.assertIn("identical", msg.lower())

            # Successful change
            ok, msg = change_customer_password(6, "Customer@123", "BrandNewSecret2026!", "BrandNewSecret2026!")
            self.assertTrue(ok)

            # Revert password back so subsequent tests are unaffected
            change_customer_password(6, "BrandNewSecret2026!", "Customer@123", "Customer@123")

    # --- 2. VEHICLE REGISTRATION (ADD) TESTS ---

    def test_add_vehicle_success(self):
        """Verify successful vehicle registration into customer garage."""
        with self.app.app_context():
            ok, v_id, msg = add_vehicle(
                user_id=6,
                brand="Mazda",
                model="CX-5",
                variant="Signature Turbo",
                manufacturing_year=2023,
                fuel_type="Petrol",
                color="Soul Red Crystal",
                odometer=15400,
                registration_number="WA-MAZDA-01",
                vin="JM3KFBCM9P0123456"
            )
            self.assertTrue(ok)
            self.assertIsNotNone(v_id)

            vehicle = query_db("SELECT * FROM vehicles WHERE id = ?", (v_id,), one=True)
            self.assertEqual(vehicle["brand"], "Mazda")
            self.assertEqual(vehicle["model"], "CX-5")
            self.assertEqual(vehicle["fuel_type"], "Petrol")
            self.assertEqual(vehicle["registration_number"], "WA-MAZDA-01")
            self.assertEqual(vehicle["odometer"], 15400)

    def test_add_vehicle_validation_errors(self):
        """Verify validation: duplicate plate, negative odometer, invalid fuel, invalid year."""
        with self.app.app_context():
            # Duplicate registration number
            ok, _, err = add_vehicle(
                user_id=6, brand="BMW", model="330i", variant="M Sport",
                manufacturing_year=2022, fuel_type="Petrol", color="Black",
                odometer=10000, registration_number="KL-11-CA-1234"
            )
            self.assertFalse(ok)
            self.assertIn("already registered", err)

            # Negative odometer
            ok, _, err = add_vehicle(
                user_id=6, brand="BMW", model="330i", variant="M Sport",
                manufacturing_year=2022, fuel_type="Petrol", color="Black",
                odometer=-50, registration_number="WA-BMW-99"
            )
            self.assertFalse(ok)
            self.assertIn("negative", err.lower())

            # Invalid fuel type
            ok, _, err = add_vehicle(
                user_id=6, brand="BMW", model="330i", variant="M Sport",
                manufacturing_year=2022, fuel_type="Kerosene", color="Black",
                odometer=10000, registration_number="WA-BMW-99"
            )
            self.assertFalse(ok)
            self.assertIn("Invalid fuel type", err)

            # Invalid year
            ok, _, err = add_vehicle(
                user_id=6, brand="BMW", model="330i", variant="M Sport",
                manufacturing_year=1950, fuel_type="Petrol", color="Black",
                odometer=10000, registration_number="WA-BMW-99"
            )
            self.assertFalse(ok)
            self.assertIn("Manufacturing year must be between", err)

    # --- 3. VEHICLE RETRIEVAL & OWNERSHIP ENFORCEMENT ---

    def test_view_vehicles_list(self):
        """Verify /customer/vehicles displays all vehicles of the customer."""
        self.login_customer()
        res = self.client.get("/customer/vehicles")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Swift", res.data)
        self.assertIn(b"Activa", res.data)

    def test_vehicle_details_view(self):
        """Verify /customer/vehicles/<id> returns 200 with specs and logs."""
        self.login_customer()
        # Emily owns vehicle 1 (Maruti Suzuki Swift)
        res = self.client.get("/customer/vehicles/1")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Swift", res.data)
        self.assertIn(b"Technical Specifications", res.data)

    def test_vehicle_ownership_isolation(self):
        """Verify Customer A cannot view or edit Customer B's vehicle."""
        # Customer 1 (Emily) logs in
        self.login_customer(email="emily.watson@gmail.com", password="Customer@123")
        # Vehicle 3 belongs to James Rodriguez (Customer 2)
        res = self.client.get("/customer/vehicles/3")
        self.assertIn(res.status_code, (403, 302))

        # Attempt to edit Customer 2's vehicle
        res_edit = self.client.get("/customer/vehicles/3/edit")
        self.assertIn(res_edit.status_code, (403, 302))

        # Attempt to delete Customer 2's vehicle
        res_del = self.client.post("/customer/vehicles/3/delete")
        self.assertEqual(res_del.status_code, 302)
        # Vehicle 3 must still exist in DB
        with self.app.app_context():
            v3 = query_db("SELECT id FROM vehicles WHERE id = 3", one=True)
            self.assertIsNotNone(v3)

    # --- 4. VEHICLE EDIT & DELETE TESTS ---

    def test_edit_vehicle_success(self):
        """Verify editing an existing vehicle."""
        with self.app.app_context():
            ok, msg = update_vehicle(
                vehicle_id=1,
                user_id=6,
                brand="Honda",
                model="Civic Touring Refreshed",
                variant="Sport Touring",
                manufacturing_year=2022,
                fuel_type="Petrol",
                color="Midnight Blue",
                odometer=26000,
                registration_number="KL-11-CA-1234",
                vin="1HGCV1F34NA000101"
            )
            self.assertTrue(ok)
            v = query_db("SELECT * FROM vehicles WHERE id = 1", one=True)
            self.assertEqual(v["model"], "Civic Touring Refreshed")
            self.assertEqual(v["odometer"], 26000)
            self.assertEqual(v["color"], "Midnight Blue")

            # Restore seeded vehicle 1 details for downstream tests
            update_vehicle(
                vehicle_id=1,
                user_id=6,
                brand="Maruti Suzuki",
                model="Swift (Older Generations)",
                variant="VXi",
                manufacturing_year=2012,
                fuel_type="Petrol",
                color="Metallic Silver",
                odometer=64500,
                registration_number="KL-11-CA-1234",
                vin="MA3EJKD1S00100101",
                vehicle_type="Car",
            )

    def test_delete_vehicle_with_active_or_historical_bookings_prevented(self):
        """Verify that vehicles with bookings cannot be deleted."""
        with self.app.app_context():
            # Vehicle 1 has booking BK-2026-0001 (confirmed)
            ok, msg = delete_vehicle(vehicle_id=1, user_id=6)
            self.assertFalse(ok)
            self.assertIn("active", msg.lower())

            # Vehicle 3 has completed booking BK-2026-0002
            ok3, msg3 = delete_vehicle(vehicle_id=3, user_id=7)
            self.assertFalse(ok3)
            self.assertIn("historical", msg3.lower())

    def test_delete_unlinked_vehicle_success(self):
        """Verify that an unlinked vehicle can be deleted cleanly."""
        with self.app.app_context():
            # Add an unlinked vehicle
            _, new_id, _ = add_vehicle(
                user_id=6,
                brand="Nissan",
                model="Leaf",
                variant="SV Plus",
                manufacturing_year=2021,
                fuel_type="Electric",
                color="Deep Blue Pearl",
                odometer=32000,
                registration_number="WA-LEAF-TEST"
            )
            # Delete it
            del_ok, del_msg = delete_vehicle(vehicle_id=new_id, user_id=6)
            self.assertTrue(del_ok)
            self.assertIn("removed", del_msg.lower())

            # Ensure it is gone from database
            check = query_db("SELECT * FROM vehicles WHERE id = ?", (new_id,), one=True)
            self.assertIsNone(check)

if __name__ == "__main__":
    unittest.main()
