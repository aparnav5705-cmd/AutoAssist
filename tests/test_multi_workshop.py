"""
AutoAssist - Comprehensive Multi-Workshop & System Integrity Test Suite
Verifies data isolation, customer flow, workshop controls, mechanic tasks, and admin separation.
"""

import os
import sys
import unittest
from pathlib import Path

# Ensure application root directory is on Python path
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from app import create_app
from database import get_db, init_db
from seed import seed_database
from config import TestingConfig


class AutoAssistMultiWorkshopTestCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Clean and seed test database once for test class."""
        db_path = Path(TestingConfig.DATABASE)
        if db_path.exists():
            try:
                db_path.unlink()
            except Exception:
                pass
        init_db(db_path=str(db_path))
        seed_database(db_path=str(db_path))

    def setUp(self):
        """Set up test client."""
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

    def tearDown(self):
        """Clean up application context."""
        self.app_context.pop()

    def test_01_public_homepage_isolation(self):
        """Verify public homepage is customer-focused and contains NO admin links in public nav."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        # Check customer hero & content
        self.assertIn("AutoAssist", html)
        self.assertIn("Smart Vehicle Care, Simplified.", html)
        self.assertIn("Explore Services", html)

        # Verify NO public admin navigation or DB inspection links in header/footer nav
        self.assertNotIn('href="/admin/dashboard"', html)
        self.assertNotIn('href="/admin/database"', html)

    def test_02_separate_admin_login_portal(self):
        """Verify Workshop Admin login grants access to Workshop Dashboard, while System Admin routes return 403/404."""
        # System Admin login route should return 404 or 403
        response = self.client.get("/admin/login")
        self.assertIn(response.status_code, (403, 404))

        # POST valid workshop admin credentials
        login_res = self.client.post("/auth/login", data={
            "email": "marcus@apexgarage.com",
            "password": "Workshop@123"
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)
        res_text = login_res.get_data(as_text=True)
        self.assertIn("Workshop", res_text)

        # Workshop Admin dashboard access
        dash_res = self.client.get("/workshop/dashboard")
        self.assertEqual(dash_res.status_code, 200)

    def test_03_customer_workflow_and_isolation(self):
        """Verify customer login, dashboard, vehicle management, and data isolation."""
        # Login as customer Emily Watson
        login_res = self.client.post("/auth/login", data={
            "email": "emily.watson@gmail.com",
            "password": "Customer@123"
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)

        # Check Customer Dashboard
        dash_res = self.client.get("/customer/dashboard")
        self.assertEqual(dash_res.status_code, 200)
        dash_text = dash_res.get_data(as_text=True)
        self.assertIn("Emily Watson", dash_text)

        # Verify Customer Garage displays Emily's vehicles (Maruti Suzuki Swift, Honda Activa)
        vehicles_res = self.client.get("/customer/vehicles")
        self.assertEqual(vehicles_res.status_code, 200)
        veh_text = vehicles_res.get_data(as_text=True)
        self.assertIn("Maruti Suzuki Swift", veh_text)
        self.assertIn("Honda Activa", veh_text)

        # Verify Customer CANNOT access Workshop Dashboard or Admin Dashboard
        ws_access = self.client.get("/workshop/dashboard")
        self.assertIn(ws_access.status_code, [302, 403])  # unauthorized role access blocked

    def test_04_multi_workshop_data_isolation(self):
        """
        Verify strict backend data isolation between Workshop A (Apex Garage) and Workshop B (Precision Auto Care).
        """
        # --- WORKSHOP A (Apex Garage: owner_id = 2) ---
        self.client.post("/auth/login", data={
            "email": "marcus@apexgarage.com",
            "password": "Workshop@123"
        }, follow_redirects=True)

        ws1_res = self.client.get("/workshop/dashboard")
        self.assertEqual(ws1_res.status_code, 200)
        ws1_text = ws1_res.get_data(as_text=True)
        self.assertIn("Malabar Auto Care", ws1_text)

        # Workshop A Mechanics list
        ws1_mech = self.client.get("/workshop/mechanics")
        self.assertEqual(ws1_mech.status_code, 200)
        ws1_mech_text = ws1_mech.get_data(as_text=True)
        self.assertIn("Arun Kumar", ws1_mech_text)
        self.assertNotIn("Akhil Mathew", ws1_mech_text)  # Akhil belongs to Workshop B

        # Logout Workshop A
        self.client.get("/auth/logout")

        # --- WORKSHOP B (Cochin Motor Works) ---
        self.client.post("/auth/login", data={
            "email": "sarah@precisionauto.com",
            "password": "Workshop@123"
        }, follow_redirects=True)

        ws2_res = self.client.get("/workshop/dashboard")
        self.assertEqual(ws2_res.status_code, 200)
        ws2_text = ws2_res.get_data(as_text=True)
        self.assertIn("Cochin Motor Works", ws2_text)

        # Workshop B Mechanics list
        ws2_mech = self.client.get("/workshop/mechanics")
        self.assertEqual(ws2_mech.status_code, 200)
        ws2_mech_text = ws2_mech.get_data(as_text=True)
        self.assertIn("Akhil Mathew", ws2_mech_text)
        self.assertNotIn("Arun Kumar", ws2_mech_text)  # Arun belongs to Workshop A

    def test_05_mechanic_workflow(self):
        """Verify mechanic login, assigned jobs view, and progress tracking."""
        # Login as Mechanic Arun Kumar (Workshop A)
        login_res = self.client.post("/auth/login", data={
            "email": "david.m@apexgarage.com",
            "password": "Mech@123"
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)

        mech_res = self.client.get("/mechanic/dashboard")
        self.assertEqual(mech_res.status_code, 200)
        mech_text = mech_res.get_data(as_text=True)
        self.assertIn("Arun Kumar", mech_text)
        self.assertIn("Assigned Jobs", mech_text)


if __name__ == "__main__":
    unittest.main()
