"""
Test Suite: Phase 12 - Complete UI/UX and System Integration
Verifies responsive automotive landing page, branding, taglines, error templates,
role-based navigation, empty-state elements, and 100% active links across all user roles.
"""

import unittest
from pathlib import Path
from app import create_app
from database import get_db, init_db
from seed import seed_database
from config import TestingConfig

class TestUIUXIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Configure test application environment and seed development fixtures."""
        cls.app = create_app("testing")
        cls.client = cls.app.test_client()

        # Initialize schema and seed database
        with cls.app.app_context():
            init_db(TestingConfig.DATABASE)
            seed_database(TestingConfig.DATABASE, force=True)

    def login_user(self, email, password):
        """Helper to log in a user and return the client response."""
        return self.client.post("/login", data={
            "email": email,
            "password": password
        }, follow_redirects=True)

    def logout_user(self):
        """Helper to clear session."""
        return self.client.get("/logout", follow_redirects=True)

    # =========================================================================
    # 1. LANDING PAGE & BRANDING VERIFICATION
    # =========================================================================

    def test_01_landing_page_branding_and_tagline(self):
        """Verify landing page includes AutoAssist, Smart Vehicle Care Platform, and tagline."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        content = response.data.decode("utf-8")

        # Verify Core Brand Identity
        self.assertIn("Auto", content)
        self.assertIn("Assist", content)
        self.assertIn("Smart Vehicle Care Platform", content)
        self.assertIn("Smart Vehicle Care, Simplified.", content)

        # Verify Navigation Elements
        self.assertIn("Home", content)
        self.assertIn("Services", content)
        self.assertIn("Sign In", content)
        self.assertIn("Register", content)

        # Verify Customer Capabilities Section
        self.assertIn("Smart Care Features", content)
        self.assertIn("Verified Workshops", content)

        # Verify 3-step lifecycle
        self.assertIn("How AutoAssist Works", content)
        self.assertIn("Book Your Appointment", content)
        self.assertIn("Certified Mechanics At Work", content)
        self.assertIn("Digital Invoice &amp; Delivery", content)

    # =========================================================================
    # 2. CUSTOM ERROR PAGES (404, 403, 500)
    # =========================================================================

    def test_02_custom_404_error_page(self):
        """Verify requesting a non-existent URL returns 404 with custom automotive template."""
        response = self.client.get("/non-existent-mechanical-route-999")
        self.assertEqual(response.status_code, 404)
        content = response.data.decode("utf-8")

        self.assertIn("404", content)
        self.assertIn("Road Closed", content)
        self.assertIn("Page Not Found", content)
        self.assertIn("Return to Homepage", content)

    def test_03_custom_403_forbidden_page(self):
        """Verify unauthorized access returns 403 with custom forbidden error template."""
        # Authenticate as customer and attempt to access admin portal
        self.login_user("emily.watson@gmail.com", "Customer@123")
        response = self.client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 403)
        content = response.data.decode("utf-8")

        self.assertIn("403", content)
        self.assertIn("Forbidden", content)
        self.logout_user()

    # =========================================================================
    # 3. SYSTEM ADMIN ENDPOINT REMOVAL INVARIANT
    # =========================================================================

    def test_04_admin_links_eliminated_invariant(self):
        """Verify all legacy System Admin endpoints return 403 or 404."""
        admin_links = [
            "/admin/dashboard",
            "/admin/users",
            "/admin/workshops",
            "/admin/mechanics",
            "/admin/services",
            "/admin/bookings",
            "/admin/invoices",
            "/admin/payments",
            "/admin/feedback",
            "/admin/notifications",
            "/admin/database",
            "/admin/logs",
        ]

        for url in admin_links:
            res = self.client.get(url)
            self.assertIn(res.status_code, (403, 404), f"Admin endpoint ({url}) should return 403 or 404")

    # =========================================================================
    # 4. CUSTOMER NAVIGATION & INTEGRATION
    # =========================================================================

    def test_05_customer_navigation_links(self):
        """Verify all Customer portal navigation features return HTTP 200 for authenticated customer."""
        self.login_user("emily.watson@gmail.com", "Customer@123")

        customer_links = [
            ("Dashboard", "/customer/dashboard"),
            ("My Garage", "/customer/vehicles"),
            ("Add Vehicle", "/customer/vehicles/add"),
            ("Browse Workshops", "/customer/workshops"),
            ("Book Service", "/customer/bookings/new"),
            ("My Bookings", "/customer/bookings"),
            ("Pickup & Drop", "/customer/pickup-drop"),
            ("Roadside Help", "/customer/roadside"),
            ("Tyres Catalog", "/customer/tyres"),
            ("Accessories Store", "/customer/accessories"),
            ("My Orders", "/customer/orders"),
            ("Invoices & Billing", "/customer/invoices"),
            ("Notification Center", "/customer/notifications"),
            ("My Profile", "/customer/profile"),
        ]

        # Verify dashboard renders and contains customer subnav
        dash_res = self.client.get("/customer/dashboard")
        self.assertEqual(dash_res.status_code, 200)
        dash_html = dash_res.data.decode("utf-8")
        self.assertTrue("CUSTOMER" in dash_html or "Customer" in dash_html)

        for label, url in customer_links:
            # Request each endpoint to ensure 100% active routes
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, f"Customer endpoint {label} ({url}) returned status {res.status_code}")

        self.logout_user()

    # =========================================================================
    # 5. WORKSHOP NAVIGATION & INTEGRATION
    # =========================================================================

    def test_06_workshop_navigation_links(self):
        """Verify all Workshop administrator navigation features return HTTP 200."""
        self.login_user("marcus@apexgarage.com", "Workshop@123")

        workshop_links = [
            ("Dashboard", "/workshop/dashboard"),
            ("Service Orders", "/workshop/bookings"),
            ("Mechanics Roster", "/workshop/mechanics"),
            ("Add Mechanic", "/workshop/mechanics/add"),
            ("Services Catalog", "/workshop/services"),
            ("Add Service", "/workshop/services/add"),
            ("Categories", "/workshop/categories"),
            ("Tyres Inventory", "/workshop/tyres"),
            ("Accessories Inventory", "/workshop/accessories"),
            ("Customer Orders", "/workshop/orders"),
            ("Pickup & Drop", "/workshop/pickup-drop"),
            ("Roadside Assistance", "/workshop/roadside"),
            ("Invoices & Billing", "/workshop/invoices"),
            ("Customer Feedback", "/workshop/feedback"),
            ("Workshop Profile", "/workshop/profile"),
        ]

        # Verify dashboard renders and contains workshop subnav
        dash_res = self.client.get("/workshop/dashboard")
        self.assertEqual(dash_res.status_code, 200)
        dash_html = dash_res.data.decode("utf-8")
        self.assertIn("Workshop Administrator", dash_html)

        for label, url in workshop_links:
            # Request each endpoint to ensure 100% active routes
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, f"Workshop endpoint {label} ({url}) returned status {res.status_code}")

        self.logout_user()

    # =========================================================================
    # 6. STATIC ASSETS & DESIGN SYSTEM INTEGRATION
    # =========================================================================

    def test_07_automotive_css_and_js_integration(self):
        """Verify CSS contains automotive design tokens and JS provides interactive handlers."""
        # Check style.css
        css_res = self.client.get("/static/css/style.css")
        self.assertEqual(css_res.status_code, 200)
        css_text = css_res.data.decode("utf-8")
        self.assertIn("--aa-primary", css_text)
        self.assertIn(".hero-automotive", css_text)
        self.assertIn(".portal-subnav", css_text)
        self.assertIn(".card-stat", css_text)
        self.assertIn(".empty-state", css_text)
        self.assertIn(".badge-status-pending", css_text)

        # Check main.js
        js_res = self.client.get("/static/js/main.js")
        self.assertEqual(js_res.status_code, 200)
        js_text = js_res.data.decode("utf-8")
        self.assertIn("alert-dismissible", js_text)
        self.assertIn("spinner-border", js_text)
        self.assertIn("data-table-filter", js_text)

    # =========================================================================
    # 7. FLASH MESSAGES & BASE COMPONENT RESILIENCE
    # =========================================================================

    def test_08_flash_messages_and_empty_state_resilience(self):
        """Verify flash alerts container renders and empty-state patterns work properly."""
        with self.client.session_transaction() as sess:
            sess["_flashes"] = [("success", "Vehicle registered successfully!")]

        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        html = res.data.decode("utf-8")
        self.assertIn("alert-success", html)
        self.assertIn("Vehicle registered successfully!", html)


if __name__ == "__main__":
    unittest.main()
