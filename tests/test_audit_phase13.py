"""
Test Suite: Phase 13 - Complete Platform Audit, Verification, and Edge-Case Testing
Comprehensive testing across:
- Authentication & Sessions (3-Role System: Customer, Workshop Admin, Mechanic)
- Customer Module & Lifecycle
- Workshop Module & Management
- System Admin Elimination Invariant Verification
- Database Constraints, Foreign Keys & Indexes
- Security, Injection Resilience & Form Validation
"""

import unittest
import sqlite3
from app import create_app
from database import get_db, init_db, query_db
from seed import seed_database
from config import TestingConfig
from werkzeug.security import generate_password_hash, check_password_hash

class TestPhase13CompleteAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Configure test application environment and seed fixtures."""
        cls.app = create_app("testing")
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            init_db(TestingConfig.DATABASE)
            seed_database(TestingConfig.DATABASE, force=True)

    def setUp(self):
        """Ensure clean session state for every individual test."""
        self.logout()

    def login(self, email, password):
        """Login helper."""
        return self.client.post("/login", data={
            "email": email,
            "password": password
        }, follow_redirects=True)

    def logout(self):
        """Logout helper."""
        return self.client.get("/logout", follow_redirects=True)

    # =========================================================================
    # 1. AUTHENTICATION & ACCESS CONTROL AUDIT
    # =========================================================================

    def test_01_auth_registration_validation(self):
        """Test registration validation: duplicate email, duplicate phone, password length."""
        with self.app.app_context():
            # 1. Duplicate email
            res = self.client.post("/register", data={
                "name": "Duplicate Tester",
                "email": "emily.watson@gmail.com", # Already seeded
                "phone": "+1999888777",
                "password": "Password@123",
                "confirm_password": "Password@123",
                "role": "customer"
            }, follow_redirects=True)
            self.assertTrue(b"already" in res.data.lower() or b"exists" in res.data.lower())

            # 2. Duplicate phone
            res2 = self.client.post("/register", data={
                "name": "Duplicate Phone Tester",
                "email": "new.unique.user@gmail.com",
                "phone": "+1000000006", # Emily Watson's phone
                "password": "Password@123",
                "confirm_password": "Password@123",
                "role": "customer"
            }, follow_redirects=True)
            self.assertIn(b"phone", res2.data.lower())

            # 3. Password mismatch
            res3 = self.client.post("/register", data={
                "name": "Mismatch Tester",
                "email": "mismatch@gmail.com",
                "phone": "+1999888001",
                "password": "Password@123",
                "confirm_password": "Mismatch@123",
                "role": "customer"
            }, follow_redirects=True)
            self.assertIn(b"match", res3.data.lower())

    def test_02_auth_login_and_suspended_handling(self):
        """Test login with wrong password and suspended user handling."""
        with self.app.app_context():
            # Wrong password
            res = self.client.post("/login", data={
                "email": "emily.watson@gmail.com",
                "password": "WrongPassword999"
            }, follow_redirects=True)
            self.assertIn(b"invalid", res.data.lower())

            # Suspend a test user and verify login rejection
            db = get_db(TestingConfig.DATABASE)
            db.execute("UPDATE users SET status = 'suspended' WHERE id = 7")
            db.commit()

            res_susp = self.client.post("/login", data={
                "email": "james.rodriguez@gmail.com",
                "password": "Customer@123"
            }, follow_redirects=True)
            self.assertTrue(b"suspended" in res_susp.data.lower() or b"inactive" in res_susp.data.lower() or b"invalid" in res_susp.data.lower())

            # Re-activate user 7
            db.execute("UPDATE users SET status = 'active' WHERE id = 7")
            db.commit()

    def test_03_auth_forgot_and_reset_password(self):
        """Test forgot password token generation and password reset flow."""
        with self.app.app_context():
            from services.auth_service import create_password_reset_token, reset_password_with_token

            # Generate token for user 6
            ok_tok, user_dict, token, msg_tok = create_password_reset_token("emily.watson@gmail.com")
            self.assertTrue(ok_tok)
            self.assertIsNotNone(token)

            # Consume token and update password
            ok, msg = reset_password_with_token(token, "NewSecret@2026", "NewSecret@2026")
            self.assertTrue(ok)

            # Verify password was updated and hashed
            user = query_db("SELECT password_hash FROM users WHERE email = ?", ("emily.watson@gmail.com",), one=True)
            self.assertTrue(check_password_hash(user["password_hash"], "NewSecret@2026"))

            # Token must be single-use: reuse should fail
            ok_reuse, _ = reset_password_with_token(token, "AnotherPass@123", "AnotherPass@123")
            self.assertFalse(ok_reuse)

            # Restore original password for subsequent tests
            _, _, restore_tok, _ = create_password_reset_token("emily.watson@gmail.com")
            reset_password_with_token(restore_tok, "Customer@123", "Customer@123")

    # =========================================================================
    # 2. CUSTOMER MODULE AUDIT
    # =========================================================================

    def test_04_customer_vehicles_and_booking_lifecycle(self):
        """Test customer vehicle registration, duplicate prevention, and booking creation."""
        self.login("emily.watson@gmail.com", "Customer@123")

        with self.app.app_context():
            # Add new vehicle
            res_v = self.client.post("/customer/vehicles/add", data={
                "brand": "Hyundai",
                "model": "Elantra",
                "variant": "Limited",
                "manufacturing_year": "2022",
                "registration_number": "REG-HYU-999",
                "fuel_type": "Petrol",
                "color": "Electric Blue",
                "odometer": "15000"
            }, follow_redirects=True)
            self.assertEqual(res_v.status_code, 200)

            # Verify duplicate registration number is rejected
            res_dup = self.client.post("/customer/vehicles/add", data={
                "brand": "Hyundai",
                "model": "Sonata",
                "manufacturing_year": "2022",
                "registration_number": "REG-HYU-999", # Same registration number
                "fuel_type": "Petrol",
                "color": "Silver",
                "odometer": "1000"
            }, follow_redirects=True)
            self.assertIn(b"already registered", res_dup.data.lower())

            # Create service booking for this vehicle at workshop 1
            v_row = query_db("SELECT id FROM vehicles WHERE registration_number = 'REG-HYU-999'", one=True)
            self.assertIsNotNone(v_row)

            res_bk = self.client.post("/customer/bookings/new", data={
                "workshop_id": 1,
                "vehicle_id": v_row["id"],
                "booking_type": "normal",
                "booking_date": "2026-11-10",
                "preferred_time_slot": "11:00 AM",
                "problem_description": "Standard brake inspection and fluid flush.",
                "service_ids": [1] # Full Synthetic Oil
            }, follow_redirects=True)
            self.assertEqual(res_bk.status_code, 200)

        self.logout()

    def test_05_customer_pickup_drop_and_roadside(self):
        """Test customer pickup/drop and roadside requests lifecycle."""
        self.login("emily.watson@gmail.com", "Customer@123")

        with self.app.app_context():
            # Create pickup/drop request
            res_pd = self.client.post("/customer/pickup-drop/new", data={
                "workshop_id": 1,
                "booking_id": 1,
                "pickup_address": "456 Oak Avenue, Apt 3B",
                "drop_address": "456 Oak Avenue, Apt 3B",
                "scheduled_pickup_time": "2026-11-12T09:00",
                "contact_phone": "+1000000006",
                "special_instructions": "Gate code is #1234"
            }, follow_redirects=True)
            self.assertEqual(res_pd.status_code, 200)

            # Create roadside assistance request
            res_rs = self.client.post("/customer/roadside/new", data={
                "workshop_id": 1,
                "vehicle_id": 1,
                "issue_type": "flat_tyre",
                "breakdown_location": "I-5 Northbound Mile Marker 174",
                "contact_phone": "+1000000006",
                "description": "Right rear tyre flat, vehicle safely pulled to shoulder."
            }, follow_redirects=True)
            self.assertEqual(res_rs.status_code, 200)

        self.logout()

    def test_06_customer_invoices_and_payments(self):
        """Test customer viewing invoices and recording payment settlements."""
        self.login("james.rodriguez@gmail.com", "Customer@123")

        with self.app.app_context():
            # Check invoices list
            res_inv = self.client.get("/customer/invoices")
            self.assertEqual(res_inv.status_code, 200)

            # View existing invoice 1
            res_inv1 = self.client.get("/customer/invoices/1")
            self.assertEqual(res_inv1.status_code, 200)
            self.assertIn(b"INV-2026-0001", res_inv1.data)

            # Print invoice 1
            res_prn = self.client.get("/customer/invoices/1/print")
            self.assertEqual(res_prn.status_code, 200)

        self.logout()

    def test_07_customer_notifications_and_feedback(self):
        """Test customer notifications center, read operations, and feedback submission."""
        self.login("james.rodriguez@gmail.com", "Customer@123")

        with self.app.app_context():
            # View notifications
            res_notif = self.client.get("/customer/notifications")
            self.assertEqual(res_notif.status_code, 200)

            # Mark all as read
            res_read_all = self.client.post("/customer/notifications/read-all", follow_redirects=True)
            self.assertEqual(res_read_all.status_code, 200)

            # Submit customer feedback on completed booking 2
            res_fb = self.client.post("/customer/bookings/2/feedback", data={
                "rating": 5,
                "comments": "Outstanding diagnostic precision and timely completion!"
            }, follow_redirects=True)
            self.assertEqual(res_fb.status_code, 200)

        self.logout()

    # =========================================================================
    # 3. WORKSHOP MODULE AUDIT
    # =========================================================================

    def test_08_workshop_mechanics_and_services(self):
        """Test workshop management of mechanics roster and service catalog."""
        self.login("marcus@apexgarage.com", "Workshop@123")

        with self.app.app_context():
            # Add new mechanic
            res_mech = self.client.post("/workshop/mechanics/add", data={
                "name": "Audit Test Mechanic",
                "email": "test.mechanic@apexgarage.com",
                "phone": "+1999555123",
                "specialization": "Suspension & Brake Overhaul",
                "experience_years": "5",
                "availability_status": "available",
                "employment_status": "active"
            }, follow_redirects=True)
            self.assertEqual(res_mech.status_code, 200)

            # Add new service package
            res_srv = self.client.post("/workshop/services/add", data={
                "name": "Synthetic Brake Fluid Flush",
                "category_id": 2, # Brakes & Safety
                "description": "Complete bleeding and fluid flush with DOT 4 synthetic fluid.",
                "price": "79.99",
                "estimated_duration": "45",
                "active": "1"
            }, follow_redirects=True)
            self.assertEqual(res_srv.status_code, 200)

            # View mechanics list
            res_m_list = self.client.get("/workshop/mechanics")
            self.assertEqual(res_m_list.status_code, 200)
            self.assertIn(b"Audit Test Mechanic", res_m_list.data)

        self.logout()

    def test_09_workshop_booking_progression_and_invoice(self):
        """Test workshop status update, mechanic assignment, and invoice generation."""
        self.login("marcus@apexgarage.com", "Workshop@123")

        with self.app.app_context():
            # Assign mechanic 1 to booking 1
            res_assign = self.client.post("/workshop/bookings/1/assign-mechanic", data={
                "mechanic_id": 1,
                "notes": "Assigned lead diagnostic technician"
            }, follow_redirects=True)
            self.assertEqual(res_assign.status_code, 200)

            # Progress status to 'in_progress'
            res_prog = self.client.post("/workshop/bookings/1/update-status", data={
                "status": "in_progress",
                "notes": "Vehicle positioned on Bay 3, teardown initiated."
            }, follow_redirects=True)
            self.assertEqual(res_prog.status_code, 200)

            # Complete service
            res_comp = self.client.post("/workshop/bookings/1/update-status", data={
                "status": "completed",
                "notes": "All service items verified and road-tested successfully."
            }, follow_redirects=True)
            self.assertEqual(res_comp.status_code, 200)

            # Generate invoice for booking 1
            res_inv = self.client.post("/workshop/bookings/1/generate-invoice", data={
                "tax_rate": "8.5",
                "discount": "10.00"
            }, follow_redirects=True)
            self.assertEqual(res_inv.status_code, 200)

            # Verify invoice created with calculated totals
            inv = query_db("SELECT id, grand_total, status FROM invoices WHERE booking_id = 1", one=True)
            self.assertIsNotNone(inv)
            self.assertGreater(inv["grand_total"], 0)

            # Record payment by workshop admin
            res_pay = self.client.post(f"/workshop/invoices/{inv['id']}/record-payment", data={
                "amount": str(inv["grand_total"]),
                "payment_method": "UPI",
                "transaction_reference": "UPI-REF-2026-AUDIT",
                "notes": "Settled via digital QR"
            }, follow_redirects=True)
            self.assertEqual(res_pay.status_code, 200)

        self.logout()

    def test_10_workshop_tyres_and_accessories_inventory(self):
        """Test workshop tyres and accessories inventory management."""
        self.login("marcus@apexgarage.com", "Workshop@123")

        with self.app.app_context():
            # Add tyre
            res_t = self.client.post("/workshop/tyres/add", data={
                "brand": "Pirelli",
                "model": "P Zero Sport",
                "size": "245/40R19",
                "speed_rating": "Y",
                "load_index": "98",
                "tyre_type": "Summer",
                "price": "240.00",
                "stock_quantity": "8"
            }, follow_redirects=True)
            self.assertEqual(res_t.status_code, 200)

            # Add accessory
            res_a = self.client.post("/workshop/accessories/add", data={
                "name": "Magnetic 15W Qi Fast Charger",
                "category": "Electronics",
                "description": "High-speed wireless vent mount charger",
                "price": "45.00",
                "stock_quantity": "15"
            }, follow_redirects=True)
            self.assertEqual(res_a.status_code, 200)

        self.logout()

    # =========================================================================
    # 4. SYSTEM ADMIN REMOVAL INVARIANT AUDIT
    # =========================================================================

    def test_11_admin_role_and_endpoint_elimination(self):
        """Verify System Admin endpoints return 403/404 across all user session types."""
        # 1. Unauthenticated -> 403 / 404
        res_db = self.client.get("/admin/database")
        self.assertIn(res_db.status_code, (403, 404))

        # 2. Workshop Admin logged in -> 403 / 404 on /admin/*
        self.login("marcus@apexgarage.com", "Workshop@123")
        res_adm_dash = self.client.get("/admin/dashboard")
        self.assertIn(res_adm_dash.status_code, (403, 404))
        self.logout()

        # 3. Direct service verification of database metadata
        with self.app.app_context():
            from services.admin_service import get_all_database_tables_metadata
            tables = get_all_database_tables_metadata()
            self.assertEqual(len(tables), 24)

    # =========================================================================
    # 5. DATABASE INTEGRITY, CONSTRAINTS & FOREIGN KEYS AUDIT
    # =========================================================================

    def test_12_database_foreign_keys_and_check_constraints(self):
        """Verify SQLite enforces foreign keys and check constraints."""
        with self.app.app_context():
            db = get_db(TestingConfig.DATABASE)

            # 1. Foreign Key Enforced: inserting vehicle with non-existent user_id must fail
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "INSERT INTO vehicles (user_id, brand, model, registration_number, fuel_type) VALUES (?, ?, ?, ?, ?)",
                    (999999, "FakeBrand", "FakeModel", "REG-FK-FAIL", "Petrol")
                )

            # 2. Check Constraint: negative odometer must fail
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "INSERT INTO vehicles (user_id, brand, model, registration_number, fuel_type, odometer) VALUES (?, ?, ?, ?, ?, ?)",
                    (6, "Honda", "Civic", "REG-CHK-FAIL", "Petrol", -50)
                )

            # 3. Check Constraint: invalid rating (> 5) in feedback must fail
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "INSERT INTO feedback (booking_id, user_id, workshop_id, rating, comments) VALUES (?, ?, ?, ?, ?)",
                    (999999, 6, 1, 6, "Invalid 6 stars rating")
                )

            # 4. Check Constraint: invalid role in users must fail
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "INSERT INTO users (name, email, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                    ("Hacker", "hacker@test.com", "+1000000999", "hash123", "unauthorized_role")
                )

    # =========================================================================
    # 6. SECURITY & SQL INJECTION RESILIENCE AUDIT
    # =========================================================================

    def test_13_security_sql_injection_resilience(self):
        """Verify application resilience against SQL injection across inputs and search."""
        # 1. SQL Injection payload in login email
        res_login = self.client.post("/login", data={
            "email": "' OR '1'='1' --",
            "password": "' OR '1'='1' --"
        }, follow_redirects=True)
        self.assertIn(b"invalid", res_login.data.lower())

        # 2. SQL Injection payload in vehicle search
        self.login("emily.watson@gmail.com", "Customer@123")
        res_search = self.client.get("/customer/workshops?search=' UNION SELECT * FROM users --")
        self.assertEqual(res_search.status_code, 200)

        self.logout()

    def test_14_security_unauthorized_role_isolation(self):
        """Verify strict authorization: customer blocked from workshop and admin modules."""
        # Authenticate as customer
        self.login("emily.watson@gmail.com", "Customer@123")

        # Attempt to access workshop dashboard
        res_ws = self.client.get("/workshop/dashboard")
        self.assertEqual(res_ws.status_code, 403)

        # Attempt to access admin dashboard
        res_adm = self.client.get("/admin/dashboard")
        self.assertIn(res_adm.status_code, (403, 404))

        # Attempt to access admin database
        res_db = self.client.get("/admin/database")
        self.assertIn(res_db.status_code, (403, 404))

        self.logout()


if __name__ == "__main__":
    unittest.main()
