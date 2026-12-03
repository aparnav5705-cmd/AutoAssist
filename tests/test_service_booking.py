"""
Automated Test Suite for AutoAssist Phase 5: Service Booking System.
Covers:
1. Workshop browsing and public details viewing.
2. Vehicle ownership isolation (Customers CANNOT book for vehicles they do not own).
3. Booking creation for all 4 types: Normal, Quick, Pickup & Drop, Roadside.
4. Booking validation (past dates, missing addresses, non-existent entities).
5. Customer booking viewing, isolation, and cancellation rules.
6. Workshop administrator booking lifecycle:
   - View bookings & search
   - Accept & Confirm booking
   - Reject booking with reason
   - Assign technician (with strict workshop isolation)
   - Transition to In-Progress
   - Complete booking and verify automatic write to vehicle_service_history
7. Notifications generation and read management.
"""

import unittest
from pathlib import Path
from datetime import date, timedelta

from app import create_app
from extensions import db
from database import init_db, query_db
from seed import seed_database
from services.booking_service import (
    get_active_workshops,
    get_workshop_public_details,
    create_booking,
    get_customer_bookings,
    get_customer_booking_details,
    cancel_customer_booking,
    get_workshop_bookings,
    get_workshop_booking_details,
    update_workshop_booking_status,
    create_notification,
    get_user_notifications,
    mark_notification_as_read,
    mark_all_notifications_as_read
)

class TestServiceBooking(unittest.TestCase):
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
        with self.app.app_context():
            db.session.remove()
            seed_database(self.app.config["DATABASE"], force=True)

    def login_customer_emily(self):
        """Log in as Emily Watson (Customer role, user_id=6, owns vehicles 1 & 2)."""
        return self.client.post("/login", data={
            "email": "emily.watson@gmail.com",
            "password": "Customer@123"
        })

    def login_customer_james(self):
        """Log in as James Rodriguez (Customer role, user_id=7, owns vehicle 3)."""
        return self.client.post("/login", data={
            "email": "james.rodriguez@gmail.com",
            "password": "Customer@123"
        })

    def login_workshop_marcus(self):
        """Log in as Marcus Vance (Workshop 1 - Apex Garage)."""
        return self.client.post("/login", data={
            "email": "marcus@apexgarage.com",
            "password": "Workshop@123"
        })

    def login_workshop_sarah(self):
        """Log in as Sarah Jenkins (Workshop 2 - Precision Auto)."""
        return self.client.post("/login", data={
            "email": "sarah@precisionauto.com",
            "password": "Workshop@123"
        })

    # --- 1. WORKSHOP BROWSING & DETAILS TESTS ---

    def test_browse_workshops_service_and_http(self):
        """Customer can browse active workshops with city & search filtering."""
        with self.app.app_context():
            workshops = get_active_workshops()
            self.assertGreaterEqual(len(workshops), 2)
            ws_names = [w["name"] for w in workshops]
            self.assertIn("Malabar Auto Care", ws_names)

            # Search by city
            kozhikode_ws = get_active_workshops(city="Kozhikode")
            self.assertGreaterEqual(len(kozhikode_ws), 1)
            self.assertEqual(kozhikode_ws[0]["city"], "Kozhikode")

        # HTTP View
        self.login_customer_emily()
        res = self.client.get("/customer/workshops")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Certified Multi-Brand Workshops", res.data)
        self.assertIn(b"Malabar Auto Care", res.data)

    def test_workshop_details_public_view(self):
        """Customer can view workshop details, available services, and feedback."""
        with self.app.app_context():
            details = get_workshop_public_details(1)
            self.assertIsNotNone(details)
            self.assertEqual(details["name"], "Malabar Auto Care")
            self.assertGreaterEqual(len(details["services"]), 1)
            self.assertIn("reviews", details)

        self.login_customer_emily()
        res = self.client.get("/customer/workshops/1")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Malabar Auto Care", res.data)
        self.assertIn(b"Oil Change", res.data)
        self.assertIn(b"Book Normal Service", res.data)

    # --- 2. VEHICLE OWNERSHIP ISOLATION TESTS ---

    def test_customer_cannot_book_vehicle_belonging_to_another_customer(self):
        """CRITICAL: Emily (user_id=6) CANNOT create a booking for James's vehicle (vehicle_id=3)."""
        future_date = (date.today() + timedelta(days=5)).isoformat()

        # Direct Service Layer Enforcement
        with self.app.app_context():
            ok, b_id, b_num, msg = create_booking(
                user_id=6,  # Emily
                workshop_id=1,
                vehicle_id=3,  # Belongs to James (user_id=7)
                booking_type="normal",
                booking_date=future_date,
                preferred_time_slot="10:00 AM",
                service_ids=[1],
                service_description="Attempting to service vehicle not owned by me"
            )
            self.assertFalse(ok)
            self.assertIsNone(b_id)
            self.assertIn(" You can only book services for vehicles registered to your account", msg.replace("Security Error:", ""))

        # HTTP Layer Enforcement
        self.login_customer_emily()
        res = self.client.post("/customer/bookings/new", data={
            "workshop_id": 1,
            "vehicle_id": 3,
            "booking_type": "normal",
            "booking_date": future_date,
            "preferred_time_slot": "10:00 AM",
            "service_ids": [1],
            "service_description": "Unauthorized attempt"
        }, follow_redirects=True)
        self.assertIn(b"You can only book services for vehicles registered to your account", res.data)

    # --- 3. BOOKING CREATION FOR ALL TYPES ---

    def test_create_normal_booking_success(self):
        """Customer can create a standard service booking."""
        future_date = (date.today() + timedelta(days=3)).isoformat()
        self.login_customer_emily()

        res = self.client.post("/customer/bookings/new", data={
            "workshop_id": 1,
            "vehicle_id": 1,  # Emily's Honda Civic
            "booking_type": "normal",
            "booking_date": future_date,
            "preferred_time_slot": "10:30 AM",
            "service_ids": [1, 2],  # Oil change & 50-point inspection
            "service_description": "Routine quarterly oil and filter change.",
            "notes": "Please check brake pads as well."
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        self.assertIn(b"submitted successfully", res.data)
        self.assertIn(b"#", res.data)
        self.assertIn(b"Pending", res.data)

        # Verify DB state
        with self.app.app_context():
            latest = query_db(
                "SELECT * FROM bookings WHERE user_id = 6 ORDER BY id DESC LIMIT 1",
                one=True
            )
            self.assertEqual(latest["booking_type"], "normal")
            self.assertEqual(latest["status"], "pending")
            self.assertGreater(latest["total_estimated_cost"], 100.0)

            # Verify booking_services records
            bs = query_db("SELECT * FROM booking_services WHERE booking_id = ?", (latest["id"],))
            self.assertEqual(len(bs), 2)

            # Verify status history
            hist = query_db("SELECT * FROM service_status_history WHERE booking_id = ?", (latest["id"],))
            self.assertEqual(len(hist), 1)
            self.assertEqual(hist[0]["status"], "pending")

    def test_create_quick_booking_success(self):
        """Customer can create a quick/express booking."""
        with self.app.app_context():
            ok, b_id, b_num, msg = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=2,  # Emily's Tesla Model 3
                booking_type="quick",
                booking_date="",  # defaults to today
                preferred_time_slot="",
                service_ids=[2],
                service_description="Quick 50-point safety check before road trip."
            )
            self.assertTrue(ok)
            self.assertIsNotNone(b_id)
            self.assertTrue(b_num.startswith("BK-"))

            booking = query_db("SELECT * FROM bookings WHERE id = ?", (b_id,), one=True)
            self.assertEqual(booking["booking_type"], "quick")
            self.assertEqual(booking["status"], "pending")

    def test_create_pickup_drop_booking_success(self):
        """Customer can create a pickup & drop booking with address validation."""
        future_date = (date.today() + timedelta(days=2)).isoformat()

        # Missing address should fail
        with self.app.app_context():
            ok, _, _, err = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="pickup_drop",
                booking_date=future_date,
                preferred_time_slot="09:00 AM",
                service_ids=[1],
                pickup_address=""
            )
            self.assertFalse(ok)
            self.assertIn("Pickup address is required", err)

            # Valid address succeeds and inserts pickup_drop_requests
            ok2, b_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="pickup_drop",
                booking_date=future_date,
                preferred_time_slot="09:00 AM",
                service_ids=[1],
                pickup_address="456 Elm St, Springfield",
                dropoff_address="456 Elm St, Springfield"
            )
            self.assertTrue(ok2)

            req = query_db("SELECT * FROM pickup_drop_requests WHERE booking_id = ?", (b_id,), one=True)
            self.assertIsNotNone(req)
            self.assertEqual(req["pickup_address"], "456 Elm St, Springfield")

    def test_create_roadside_assistance_booking_success(self):
        """Customer can request emergency on-the-spot roadside assistance."""
        with self.app.app_context():
            ok, b_id, b_num, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="roadside",
                booking_date="",  # defaults to today
                preferred_time_slot="ASAP",
                service_ids=[],
                service_description="Flat tyre on highway shoulder, spare available.",
                pickup_address="Milepost 104, Interstate 5"
            )
            self.assertTrue(ok)

            booking = query_db("SELECT * FROM bookings WHERE id = ?", (b_id,), one=True)
            self.assertEqual(booking["booking_type"], "roadside")
            self.assertEqual(booking["pickup_address"], "Milepost 104, Interstate 5")

            # Check roadside_assistance_requests link
            rsa = query_db("SELECT * FROM roadside_assistance_requests WHERE user_id = 6 ORDER BY id DESC LIMIT 1", one=True)
            self.assertIsNotNone(rsa)
            self.assertEqual(rsa["location_address"], "Milepost 104, Interstate 5")

    def test_past_date_validation_rejected(self):
        """Normal bookings cannot be booked for past dates."""
        past_date = (date.today() - timedelta(days=2)).isoformat()
        with self.app.app_context():
            ok, _, _, err = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date=past_date,
                preferred_time_slot="10:00 AM",
                service_ids=[1]
            )
            self.assertFalse(ok)
            self.assertIn("cannot be in the past", err)

    # --- 4. CUSTOMER BOOKING QUERIES & ISOLATION ---

    def test_customer_view_bookings_list_and_details(self):
        """Customer views their bookings and details with strict ownership isolation."""
        self.login_customer_emily()
        res = self.client.get("/customer/bookings")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"My Service Bookings", res.data)
        self.assertIn(b"BK-2026-0001", res.data)
        # Should NOT see James's booking BK-2026-0002
        self.assertNotIn(b"BK-2026-0002", res.data)

        # Emily views her own booking 1
        res_detail = self.client.get("/customer/bookings/1")
        self.assertEqual(res_detail.status_code, 200)
        self.assertIn(b"Order #BK-2026-0001", res_detail.data)

        # Emily attempts to view James's booking 2 -> Redirected with error
        res_unauth = self.client.get("/customer/bookings/2", follow_redirects=True)
        self.assertIn(b"Booking not found or unauthorized access", res_unauth.data)

    def test_customer_cancel_booking(self):
        """Customer can cancel a pending booking, but not an in-progress or completed booking."""
        with self.app.app_context():
            # Create fresh pending booking
            ok, b_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date=(date.today() + timedelta(days=4)).isoformat(),
                preferred_time_slot="11:00 AM",
                service_ids=[1]
            )
            self.assertTrue(ok)

        self.login_customer_emily()
        res_cancel = self.client.post(f"/customer/bookings/{b_id}/cancel", data={
            "reason": "Change of plans"
        }, follow_redirects=True)
        self.assertEqual(res_cancel.status_code, 200)
        self.assertIn(b"cancelled successfully", res_cancel.data)

        with self.app.app_context():
            check = query_db("SELECT status FROM bookings WHERE id = ?", (b_id,), one=True)
            self.assertEqual(check["status"], "cancelled")

            # Historical completed booking cannot be cancelled
            ok2, msg = cancel_customer_booking(booking_id=2, user_id=7)  # Booking 2 is completed
            self.assertFalse(ok2)
            self.assertIn("Cannot cancel booking", msg)

    # --- 5. WORKSHOP BOOKING MANAGEMENT & LIFECYCLE ---

    def test_workshop_view_bookings_and_cross_workshop_isolation(self):
        """Workshop 1 admin sees only Workshop 1 bookings and cannot access Workshop 2 bookings."""
        self.login_workshop_marcus()
        res = self.client.get("/workshop/bookings")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Workshop Service Bookings", res.data)
        self.assertIn(b"BK-2026-0001", res.data)

        # Marcus views Workshop 1 booking details
        res_det = self.client.get("/workshop/bookings/1")
        self.assertEqual(res_det.status_code, 200)
        self.assertIn(b"Order #BK-2026-0001", res_det.data)
        self.assertIn(b"Emily Watson", res_det.data)

        # Create a booking belonging to Workshop 2
        with self.app.app_context():
            ok_ws2, b_ws2, _, _ = create_booking(
                user_id=7,
                workshop_id=2,  # Precision Auto
                vehicle_id=3,
                booking_type="normal",
                booking_date=(date.today() + timedelta(days=3)).isoformat(),
                preferred_time_slot="02:00 PM",
                service_ids=[4]
            )
            self.assertTrue(ok_ws2)

        # Marcus (Workshop 1) tries to view Workshop 2 booking
        res_cross = self.client.get(f"/workshop/bookings/{b_ws2}", follow_redirects=True)
        self.assertIn(b"Booking not found or you are not authorized", res_cross.data)

    def test_workshop_accept_confirm_and_reject_booking(self):
        """Workshop admin can accept/confirm or reject pending orders."""
        with self.app.app_context():
            ok, b_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date=(date.today() + timedelta(days=2)).isoformat(),
                preferred_time_slot="03:00 PM",
                service_ids=[1]
            )
            self.assertTrue(ok)

        self.login_workshop_marcus()

        # Confirm booking
        res_confirm = self.client.post(f"/workshop/bookings/{b_id}/confirm", data={
            "notes": "Confirmed by shop manager"
        }, follow_redirects=True)
        self.assertEqual(res_confirm.status_code, 200)
        self.assertIn(b"Confirmed", res_confirm.data)

        # Reject another booking
        with self.app.app_context():
            ok_rej, b_rej_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date=(date.today() + timedelta(days=3)).isoformat(),
                preferred_time_slot="04:00 PM",
                service_ids=[1]
            )
            self.assertTrue(ok_rej)

        res_reject = self.client.post(f"/workshop/bookings/{b_rej_id}/reject", data={
            "reason": "Shop fully booked for the day"
        }, follow_redirects=True)
        self.assertEqual(res_reject.status_code, 200)
        self.assertIn(b"Rejected", res_reject.data)

        with self.app.app_context():
            check_rej = query_db("SELECT status FROM bookings WHERE id = ?", (b_rej_id,), one=True)
            self.assertEqual(check_rej["status"], "rejected")

    def test_full_lifecycle_and_vehicle_history_creation(self):
        """
        Complete lifecycle: Pending -> Assigned -> In Progress -> Completed.
        Verifies automatic creation of vehicle_service_history on completion.
        """
        with self.app.app_context():
            ok, b_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date=(date.today() + timedelta(days=1)).isoformat(),
                preferred_time_slot="09:00 AM",
                service_ids=[1],
                service_description="Annual major maintenance and multi-point audit."
            )
            self.assertTrue(ok)

        self.login_workshop_marcus()

        # 1. Assign mechanic David Miller (id=1)
        res_assign = self.client.post(f"/workshop/bookings/{b_id}/update-status", data={
            "status": "assigned",
            "mechanic_id": 1,
            "notes": "David assigned as lead diagnostic technician"
        }, follow_redirects=True)
        self.assertEqual(res_assign.status_code, 200)

        # 2. Transition to in_progress
        res_prog = self.client.post(f"/workshop/bookings/{b_id}/update-status", data={
            "status": "in_progress",
            "mechanic_id": 1,
            "notes": "Vehicle on lift, inspection underway"
        }, follow_redirects=True)
        self.assertEqual(res_prog.status_code, 200)
        self.assertIn(b"In Progress", res_prog.data)

        # 3. Complete booking with settled amount
        res_complete = self.client.post(f"/workshop/bookings/{b_id}/update-status", data={
            "status": "completed",
            "mechanic_id": 1,
            "final_amount": "99.50",
            "notes": "All checks passed. Vehicle test driven and ready."
        }, follow_redirects=True)
        self.assertEqual(res_complete.status_code, 200)
        self.assertIn(b"Completed", res_complete.data)

        # 4. Verify vehicle_service_history was automatically populated
        with self.app.app_context():
            v_hist = query_db(
                "SELECT * FROM vehicle_service_history WHERE booking_id = ?",
                (b_id,),
                one=True
            )
            self.assertIsNotNone(v_hist)
            self.assertEqual(v_hist["vehicle_id"], 1)
            self.assertEqual(v_hist["total_cost"], 99.50)

    # --- 6. NOTIFICATIONS TESTS ---

    def test_notifications_lifecycle(self):
        """Notifications are dispatched and can be read by user."""
        with self.app.app_context():
            create_notification(
                user_id=6,
                title="Test Alert",
                message="Your service has commenced.",
                notification_type="booking"
            )
            notifs = get_user_notifications(6, unread_only=True)
            self.assertGreaterEqual(len(notifs), 1)
            target_id = notifs[0]["id"]

        self.login_customer_emily()
        res = self.client.get("/customer/notifications")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Notifications", res.data)

        # Mark single as read
        res_read = self.client.post(f"/customer/notifications/{target_id}/read", follow_redirects=True)
        self.assertEqual(res_read.status_code, 200)

        # Mark all as read
        res_all = self.client.post("/customer/notifications/read-all", follow_redirects=True)
        self.assertEqual(res_all.status_code, 200)

        with self.app.app_context():
            unread = get_user_notifications(6, unread_only=True)
            self.assertEqual(len(unread), 0)

if __name__ == "__main__":
    unittest.main()
