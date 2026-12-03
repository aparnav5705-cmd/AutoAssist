"""
Automated Test Suite for AutoAssist Phase 4: Workshop, Mechanic and Service Management.
Covers:
1. RBAC and access controls (unauthenticated, customer forbidden, workshop admin allowed).
2. Workshop Profile viewing and editing with validation.
3. Workshop Dashboard metrics and recent orders aggregation.
4. Mechanic Management:
   - Listing with search query and status filters
   - Add mechanic with field validation
   - Edit mechanic
   - Toggle/Deactivate mechanic
   - Strict workshop isolation (Workshop 1 cannot access Workshop 2 mechanics)
5. Service Categories:
   - List categories
   - Add category and duplicate rejection
6. Services Management:
   - Listing with category and active filters
   - Add service with price and duration validation
   - Edit service
   - Toggle/Deactivate service
   - Strict workshop isolation (Workshop 1 cannot access Workshop 2 services)
"""

import unittest
from pathlib import Path

from app import create_app
from database import init_db, query_db
from seed import seed_database
from services.workshop_service import (
    get_workshop_by_owner,
    get_workshop_by_id,
    update_workshop_profile,
    get_workshop_dashboard_metrics,
    get_mechanics_by_workshop,
    get_mechanic_by_id,
    add_mechanic,
    update_mechanic,
    toggle_mechanic_status,
    get_all_categories,
    add_service_category,
    get_services_by_workshop,
    get_service_by_id,
    add_service,
    update_service,
    toggle_service_status
)

class TestWorkshopServices(unittest.TestCase):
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

    def login_workshop1(self):
        """Log in as Marcus Vance (Apex Performance Garage - Workshop 1)."""
        return self.client.post("/login", data={
            "email": "marcus@apexgarage.com",
            "password": "Workshop@123"
        })

    def login_workshop2(self):
        """Log in as Sarah Jenkins (Precision Auto Care - Workshop 2)."""
        return self.client.post("/login", data={
            "email": "sarah@precisionauto.com",
            "password": "Workshop@123"
        })

    def login_customer(self):
        """Log in as Emily Watson (Customer role)."""
        return self.client.post("/login", data={
            "email": "emily.watson@gmail.com",
            "password": "Customer@123"
        })

    # --- 1. RBAC & ROUTE ACCESS CONTROL TESTS ---

    def test_unauthenticated_access_redirects(self):
        """Unauthenticated requests to workshop routes redirect to login."""
        protected_routes = [
            "/workshop/dashboard",
            "/workshop/profile",
            "/workshop/profile/edit",
            "/workshop/mechanics",
            "/workshop/mechanics/add",
            "/workshop/categories",
            "/workshop/services",
            "/workshop/services/add",
        ]
        for route in protected_routes:
            res = self.client.get(route)
            self.assertEqual(res.status_code, 302, f"Failed on route {route}")
            self.assertIn("/login", res.headers["Location"])

    def test_customer_forbidden_from_workshop(self):
        """Customers attempting to access workshop routes receive 403 Forbidden."""
        self.login_customer()
        res = self.client.get("/workshop/dashboard")
        self.assertEqual(res.status_code, 403)
        self.assertIn(b"Forbidden", res.data)

    def test_workshop_admin_access_allowed(self):
        """Workshop admin can successfully access the workshop dashboard."""
        self.login_workshop1()
        res = self.client.get("/workshop/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Malabar Auto Care", res.data)

    # --- 2. WORKSHOP PROFILE & DASHBOARD TESTS ---

    def test_workshop_dashboard_metrics(self):
        """Verify dashboard metrics calculation for workshop."""
        with self.app.app_context():
            metrics = get_workshop_dashboard_metrics(1)
            self.assertGreaterEqual(metrics["mechanics_count"], 1)
            self.assertGreaterEqual(metrics["services_count"], 1)
            self.assertIn("total_orders", metrics)
            self.assertIn("avg_rating", metrics)

    def test_workshop_profile_view(self):
        """Verify workshop profile page renders workshop details."""
        self.login_workshop1()
        res = self.client.get("/workshop/profile")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Malabar Auto Care", res.data)
        self.assertIn(b"service@malabarautocare.com", res.data)
        self.assertIn(b"Mavoor Road", res.data)

    def test_workshop_profile_update_successful(self):
        """Verify updating workshop profile details."""
        self.login_workshop1()
        res = self.client.post("/workshop/profile/edit", data={
            "name": "Apex Master Garage & Tuning",
            "description": "Premium multi-brand diagnostics and high performance tuning.",
            "phone": "+91 98470 12001",
            "email": "contact@apexgarage.com",
            "address": "744 Evergreen Blvd",
            "city": "Kozhikode",
            "state": "Kerala",
            "pincode": "673001",
            "opening_time": "08:00 AM",
            "closing_time": "06:00 PM"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Workshop details updated successfully", res.data)
        self.assertIn(b"Apex Master Garage &amp; Tuning", res.data)

        # Restore original name for consistency
        with self.app.app_context():
            update_workshop_profile(
                1, 1, "Malabar Auto Care", "Premier multi-brand vehicle service center and diagnostic hub in Kozhikode.",
                "+91 98470 12001", "service@malabarautocare.com", "Mavoor Road", "Kozhikode", "Kerala",
                "673001", "08:30 AM", "06:30 PM"
            )

    def test_workshop_profile_update_validation_errors(self):
        """Verify validation errors on invalid profile input."""
        self.login_workshop1()
        # Blank name
        res = self.client.post("/workshop/profile/edit", data={
            "name": "  ",
            "email": "test@apexgarage.com",
            "phone": "+91 98470 12001",
            "address": "Address"
        })
        self.assertIn(b"Workshop name cannot be blank", res.data)

        # Invalid email
        res = self.client.post("/workshop/profile/edit", data={
            "name": "Apex Garage",
            "email": "invalid-email",
            "phone": "+91 98470 12001",
            "address": "Address"
        })
        self.assertIn(b"Invalid email address format", res.data)

    # --- 3. MECHANIC MANAGEMENT TESTS ---

    def test_mechanics_list_and_search(self):
        """Workshop admin sees their mechanics and can search/filter."""
        self.login_workshop1()
        res = self.client.get("/workshop/mechanics")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Arun Kumar", res.data)
        # Should not see Workshop 2's mechanic
        self.assertNotIn(b"Akhil Mathew", res.data)

        # Search query matching Arun
        res_search = self.client.get("/workshop/mechanics?q=Arun")
        self.assertIn(b"Arun Kumar", res_search.data)

        # Search query non-matching
        res_nomatch = self.client.get("/workshop/mechanics?q=NonExistentTechnician")
        self.assertNotIn(b"Arun Kumar", res_nomatch.data)

    def test_add_mechanic_success(self):
        """Workshop admin can add a new mechanic."""
        self.login_workshop1()
        res = self.client.post("/workshop/mechanics/add", data={
            "name": "Robert Taylor",
            "email": "robert.t@apexgarage.com",
            "phone": "+155501008",
            "specialization": "Transmission & Drivetrain",
            "experience_years": "5",
            "availability_status": "available",
            "employment_status": "active"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Mechanic registered successfully", res.data)
        self.assertIn(b"Robert Taylor", res.data)

    def test_add_mechanic_validation_errors(self):
        """Adding a mechanic fails with invalid fields."""
        self.login_workshop1()
        # Blank name
        res = self.client.post("/workshop/mechanics/add", data={
            "name": "  ",
            "email": "valid@apexgarage.com",
            "phone": "+155501008",
            "specialization": "Engine",
            "experience_years": "3"
        })
        self.assertIn(b"Mechanic name is required", res.data)

        # Invalid email
        res = self.client.post("/workshop/mechanics/add", data={
            "name": "Alex Smith",
            "email": "bad-email",
            "phone": "+155501008",
            "specialization": "Engine",
            "experience_years": "3"
        })
        self.assertIn(b"Invalid email address format", res.data)

        # Negative experience
        res = self.client.post("/workshop/mechanics/add", data={
            "name": "Alex Smith",
            "email": "alex@apexgarage.com",
            "phone": "+155501008",
            "specialization": "Engine",
            "experience_years": "-2"
        })
        self.assertIn(b"Experience cannot be negative", res.data)

    def test_edit_mechanic_success(self):
        """Workshop admin can update mechanic details."""
        with self.app.app_context():
            ok, mech_id, _ = add_mechanic(
                workshop_id=1,
                name="Ethan Hunt",
                email="ethan.h@apexgarage.com",
                phone="+155501010",
                specialization="Electrical Systems",
                experience_years=4
            )
            self.assertTrue(ok)

        self.login_workshop1()
        res = self.client.post(f"/workshop/mechanics/{mech_id}/edit", data={
            "name": "Ethan Hunt",
            "email": "ethan.hunt.senior@apexgarage.com",
            "phone": "+155501010",
            "specialization": "Advanced Diagnostic Systems",
            "experience_years": "5",
            "availability_status": "busy",
            "employment_status": "active"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Mechanic information updated successfully", res.data)
        self.assertIn(b"Advanced Diagnostic Systems", res.data)

    def test_deactivate_mechanic_toggle(self):
        """Toggling mechanic status changes active to inactive and vice versa."""
        with self.app.app_context():
            ok, mech_id, _ = add_mechanic(
                workshop_id=1,
                name="Temporary Tech",
                email="temp.t@apexgarage.com",
                phone="+155501011",
                specialization="General",
                experience_years=2,
                employment_status="active"
            )
            self.assertTrue(ok)

        self.login_workshop1()
        # First toggle: active -> inactive
        res = self.client.post(f"/workshop/mechanics/{mech_id}/deactivate", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"deactivated", res.data)

        with self.app.app_context():
            mech = get_mechanic_by_id(mech_id, 1)
            self.assertEqual(mech["employment_status"], "inactive")

        # Second toggle: inactive -> active
        res2 = self.client.post(f"/workshop/mechanics/{mech_id}/deactivate", follow_redirects=True)
        self.assertEqual(res2.status_code, 200)
        self.assertIn(b"activated", res2.data)

        with self.app.app_context():
            mech2 = get_mechanic_by_id(mech_id, 1)
            self.assertEqual(mech2["employment_status"], "active")

    def test_mechanic_cross_workshop_isolation(self):
        """Workshop 1 admin CANNOT edit or deactivate Workshop 2 mechanic."""
        # Akhil Mathew (id=5) belongs to Workshop 2
        with self.app.app_context():
            carlos = get_mechanic_by_id(5, workshop_id=2)
            self.assertIsNotNone(carlos)
            self.assertEqual(carlos["name"], "Akhil Mathew")

            # In service layer, query for Akhil under Workshop 1 returns None
            carlos_ws1 = get_mechanic_by_id(5, workshop_id=1)
            self.assertIsNone(carlos_ws1)

        # In HTTP layer, Marcus (Workshop 1) tries to edit Akhil
        self.login_workshop1()
        res = self.client.get("/workshop/mechanics/5/edit", follow_redirects=True)
        self.assertIn(b"Mechanic not found or you are not authorized", res.data)

        # Marcus tries to POST update to Akhil
        res_post = self.client.post("/workshop/mechanics/5/edit", data={
            "name": "Hacked Name",
            "email": "hacked@example.com",
            "phone": "+91 98470 99999",
            "specialization": "Hacking",
            "experience_years": "10",
            "availability_status": "available",
            "employment_status": "active"
        }, follow_redirects=True)
        self.assertIn(b"Mechanic not found or you are not authorized", res_post.data)

        # Marcus tries to deactivate Akhil
        res_deact = self.client.post("/workshop/mechanics/5/deactivate", follow_redirects=True)
        self.assertIn(b"Mechanic not found or unauthorized access", res_deact.data)

        # Verify Akhil remains unmodified in DB
        with self.app.app_context():
            carlos_check = get_mechanic_by_id(5, workshop_id=2)
            self.assertEqual(carlos_check["name"], "Akhil Mathew")
            self.assertIn(carlos_check["employment_status"], ("active", "senior"))

    # --- 4. SERVICE CATEGORIES TESTS ---

    def test_categories_list_and_add(self):
        """Categories can be viewed and created."""
        self.login_workshop1()
        res = self.client.get("/workshop/categories")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Scheduled Maintenance", res.data)
        self.assertIn(b"Brakes &amp; Safety", res.data)

        # Add new unique category
        res_add = self.client.post("/workshop/categories", data={
            "name": "Custom Exhaust Tuning",
            "description": "Performance headers, cat-back systems, and custom exhaust fabrication",
            "icon": "fire"
        }, follow_redirects=True)
        self.assertEqual(res_add.status_code, 200)
        self.assertIn(b"Service category created successfully", res_add.data)
        self.assertIn(b"Custom Exhaust Tuning", res_add.data)

    def test_categories_duplicate_rejected(self):
        """Duplicate category creation is properly rejected."""
        self.login_workshop1()
        res = self.client.post("/workshop/categories", data={
            "name": "Scheduled Maintenance",
            "description": "Duplicate description"
        }, follow_redirects=True)
        self.assertIn(b"already exists", res.data)

    # --- 5. SERVICES MANAGEMENT TESTS ---

    def test_services_list_and_filter(self):
        """Workshop admin sees their services and can filter by category and vehicle type."""
        self.login_workshop1()
        res = self.client.get("/workshop/services")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Oil Change", res.data)
        self.assertIn(b"Chain Adjustment and Lubrication", res.data)
        # Should not see Workshop 2's exclusive engine service price/details
        self.assertNotIn(b"1499.00</span></td>", res.data)

        # Filter by Category 1
        res_cat = self.client.get("/workshop/services?category_id=1")
        self.assertEqual(res_cat.status_code, 200)
        self.assertIn(b"Oil Change", res_cat.data)

        # Filter by Vehicle Type Two-Wheeler
        res_tw = self.client.get("/workshop/services?vehicle_type=Two-Wheeler")
        self.assertEqual(res_tw.status_code, 200)
        self.assertIn(b"Chain Adjustment and Lubrication", res_tw.data)
        self.assertNotIn(b"Denting and Painting", res_tw.data)

        # Search query
        res_search = self.client.get("/workshop/services?q=Chain")
        self.assertIn(b"Chain Adjustment and Lubrication", res_search.data)
        self.assertNotIn(b"Denting and Painting", res_search.data)

    def test_add_service_success(self):
        """Workshop admin can register a new service item."""
        self.login_workshop1()
        res = self.client.post("/workshop/services/add", data={
            "category_id": "1",
            "name": "High Mileage Engine Flush",
            "description": "Engine flush chemical treatment before synthetic oil refill",
            "price": "45.00",
            "estimated_duration": "30",
            "active": "1"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Service package registered successfully", res.data)
        self.assertIn(b"High Mileage Engine Flush", res.data)

    def test_add_service_validation_errors(self):
        """Service registration rejects missing name, negative price, or zero duration."""
        self.login_workshop1()
        # Missing name
        res = self.client.post("/workshop/services/add", data={
            "category_id": "1",
            "name": "  ",
            "price": "50.00",
            "estimated_duration": "30"
        })
        self.assertIn(b"Service name is required", res.data)

        # Negative price
        res_neg = self.client.post("/workshop/services/add", data={
            "category_id": "1",
            "name": "Bad Price Service",
            "price": "-25.00",
            "estimated_duration": "30"
        })
        self.assertIn(b"price cannot be negative", res_neg.data)

        # Non-positive duration
        res_dur = self.client.post("/workshop/services/add", data={
            "category_id": "1",
            "name": "Bad Duration Service",
            "price": "25.00",
            "estimated_duration": "0"
        })
        self.assertIn(b"duration must be greater than zero", res_dur.data)

    def test_edit_service_success(self):
        """Workshop admin can edit an existing service."""
        with self.app.app_context():
            ok, s_id, _ = add_service(
                workshop_id=1,
                category_id=1,
                name="Basic Fluid Top-up",
                description="Windshield and coolant fluid top-up",
                price=19.99,
                estimated_duration=15,
                active=1
            )
            self.assertTrue(ok)

        self.login_workshop1()
        res = self.client.post(f"/workshop/services/{s_id}/edit", data={
            "category_id": "1",
            "name": "Basic Fluid Top-up & Health Check",
            "description": "Windshield, coolant, brake fluid top-up with health inspection",
            "price": "24.99",
            "estimated_duration": "20",
            "active": "1"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Service package updated successfully", res.data)
        self.assertIn(b"Basic Fluid Top-up &amp; Health Check", res.data)

    def test_deactivate_service_toggle(self):
        """Toggling service status activates or deactivates the package."""
        with self.app.app_context():
            ok, s_id, _ = add_service(
                workshop_id=1,
                category_id=2,
                name="Seasonal Winter Tyre Swap",
                description="Swap all 4 wheels for winter studded tyres",
                price=60.00,
                estimated_duration=45,
                active=1
            )
            self.assertTrue(ok)

        self.login_workshop1()
        # Toggle: active -> inactive
        res = self.client.post(f"/workshop/services/{s_id}/deactivate", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"deactivated", res.data)

        with self.app.app_context():
            svc = get_service_by_id(s_id, 1)
            self.assertEqual(svc["active"], 0)

        # Toggle: inactive -> active
        res2 = self.client.post(f"/workshop/services/{s_id}/deactivate", follow_redirects=True)
        self.assertEqual(res2.status_code, 200)
        self.assertIn(b"activated", res2.data)

        with self.app.app_context():
            svc2 = get_service_by_id(s_id, 1)
            self.assertEqual(svc2["active"], 1)

    def test_service_cross_workshop_isolation(self):
        """Workshop 1 admin CANNOT edit or deactivate Workshop 2 service."""
        # Service 5 (Climate Control & AC Overhaul) belongs to Workshop 2
        with self.app.app_context():
            ws2_service = get_service_by_id(5, workshop_id=2)
            self.assertIsNotNone(ws2_service)
            self.assertEqual(ws2_service["workshop_id"], 2)

            # Querying under Workshop 1 returns None
            ws1_query = get_service_by_id(5, workshop_id=1)
            self.assertIsNone(ws1_query)

        # In HTTP layer, Marcus (Workshop 1) attempts to edit Workshop 2 service
        self.login_workshop1()
        res = self.client.get("/workshop/services/5/edit", follow_redirects=True)
        self.assertIn(b"Service package not found or you are not authorized", res.data)

        # Marcus attempts to POST update to Workshop 2 service
        res_post = self.client.post("/workshop/services/5/edit", data={
            "category_id": "4",
            "name": "Tampered Service Name",
            "description": "Tampered description",
            "price": "9.99",
            "estimated_duration": "10",
            "active": "1"
        }, follow_redirects=True)
        self.assertIn(b"Service package not found or you are not authorized", res_post.data)

        # Marcus attempts to deactivate Workshop 2 service
        res_deact = self.client.post("/workshop/services/5/deactivate", follow_redirects=True)
        self.assertIn(b"Service package not found or unauthorized access", res_deact.data)

        # Verify service 5 is untouched in DB
        with self.app.app_context():
            check = get_service_by_id(5, workshop_id=2)
            self.assertEqual(check["name"], "AC Repair")
            self.assertEqual(check["active"], 1)

if __name__ == "__main__":
    unittest.main()
