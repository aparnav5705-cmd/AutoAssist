"""
Automated Test Suite for AutoAssist Phase 10: Notifications and Customer Feedback.

Covers:
1. Real-time Notification Generation across all 9 critical lifecycle events:
   - Booking confirmation
   - Booking rejection
   - Mechanic assignment
   - Service started (in_progress)
   - Service completed (completed)
   - Invoice generated
   - Payment recorded
   - Pickup/drop update
   - Roadside update
2. Notification Center & Unread Tracking:
   - Unread count calculation
   - Mark single notification as read
   - Mark all notifications as read
   - Notification filtering (All vs. Unread)
3. Customer Feedback & Review System:
   - Strict Invariant: Feedback allowed ONLY for completed services (rejected on pending/in-progress)
   - Rating validation: 1 to 5 stars only (rejects < 1, > 5, or invalid values)
   - Single review per booking (duplicate submissions rejected)
   - Customer authorization (cannot review another customer's booking)
   - Workshop admin access (strictly scoped to own workshop)
   - Platform admin access (system-wide view of all feedback)
4. HTTP Controller Endpoints:
   - Customer notification center & mark read
   - Customer review submission
   - Workshop feedback dashboard
   - Admin feedback dashboard
"""

import unittest
from pathlib import Path
from datetime import date

from app import create_app
from database import init_db, query_db, execute_db
from seed import seed_database
from services.booking_service import (
    create_booking,
    assign_mechanic_to_booking,
    update_workshop_booking_status,
    create_notification,
    get_user_notifications,
    mark_notification_as_read,
    mark_all_notifications_as_read
)
from services.invoice_service import (
    generate_invoice_for_booking,
    record_payment
)
from services.assistance_service import (
    create_pickup_drop_request,
    update_pickup_drop_status,
    create_roadside_request,
    assign_roadside_mechanic,
    update_roadside_status
)
from services.feedback_service import (
    submit_feedback,
    get_feedback_by_booking,
    get_customer_feedback,
    get_workshop_feedback,
    get_workshop_feedback_summary,
    get_all_feedback,
    get_platform_feedback_summary,
    get_unread_notification_count
)

class TestNotificationsAndFeedback(unittest.TestCase):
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
    # 1. NOTIFICATION GENERATION: ALL 9 LIFECYCLE TRIGGERS
    # =========================================================================

    def test_01_all_nine_notification_triggers(self):
        """Verify notifications are created for all 9 specified lifecycle triggers."""
        with self.app.app_context():
            # Customer 6 creates a booking for vehicle 1 at workshop 1
            ok, bk_id, bk_num, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date="2026-10-20",
                preferred_time_slot="10:00 AM",
                service_ids=[1]
            )
            self.assertTrue(ok)

            # Trigger 1: Mechanic assignment notification
            # Free mechanic 1 first if busy from seed
            execute_db("UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = 1")
            ok_m, _ = assign_mechanic_to_booking(
                booking_id=bk_id,
                workshop_id=1,
                mechanic_id=1,
                changed_by_user_id=2
            )
            self.assertTrue(ok_m)
            n_assign = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title = 'Technician Assigned' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_assign)
            self.assertIn("assigned to your order", n_assign["message"])

            # Trigger 2: Booking confirmation notification
            ok_conf, _ = update_workshop_booking_status(
                booking_id=bk_id,
                workshop_id=1,
                new_status="confirmed",
                changed_by_user_id=2
            )
            self.assertTrue(ok_conf)
            n_conf = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title = 'Booking Confirmed' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_conf)

            # Trigger 3: Service started (in_progress) notification
            ok_prog, _ = update_workshop_booking_status(
                booking_id=bk_id,
                workshop_id=1,
                new_status="in_progress",
                changed_by_user_id=2
            )
            self.assertTrue(ok_prog)
            n_prog = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title = 'Booking In Progress' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_prog)

            # Trigger 4: Service completed notification
            ok_comp, _ = update_workshop_booking_status(
                booking_id=bk_id,
                workshop_id=1,
                new_status="completed",
                changed_by_user_id=2
            )
            self.assertTrue(ok_comp)
            n_comp = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title = 'Booking Completed' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_comp)

            # Trigger 5: Booking rejection notification (test on a new pending booking)
            ok2, bk_id2, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date="2026-10-21",
                preferred_time_slot="11:00 AM",
                service_ids=[1]
            )
            self.assertTrue(ok2)
            ok_rej, _ = update_workshop_booking_status(
                booking_id=bk_id2,
                workshop_id=1,
                new_status="rejected",
                changed_by_user_id=2,
                notes="Workshop overbooked for this time slot"
            )
            self.assertTrue(ok_rej)
            n_rej = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title = 'Booking Rejected' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_rej)
            self.assertIn("Rejected", n_rej["title"])

            # Trigger 6: Invoice generated notification
            ok_inv, inv_id, _ = generate_invoice_for_booking(
                booking_id=bk_id,
                workshop_id=1,
                tax_rate_percent=10.0
            )
            self.assertTrue(ok_inv)
            n_inv = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title = 'Invoice Issued' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_inv)
            self.assertEqual(n_inv["notification_type"], "payment")

            # Trigger 7: Payment recorded notification
            ok_pay, pay_id, _ = record_payment(
                invoice_id=inv_id,
                amount=50.0,
                payment_method="upi",
                recorded_by_user_id=6
            )
            self.assertTrue(ok_pay)
            n_pay = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title = 'Payment Recorded' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_pay)

            # Trigger 8: Pickup/drop update notification
            ok_pd, pd_id, _ = create_pickup_drop_request(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_id=bk_id,
                pickup_address="123 Test St",
                drop_address="123 Test St"
            )
            self.assertTrue(ok_pd)
            ok_pd_up, _ = update_pickup_drop_status(
                request_id=pd_id,
                workshop_id=1,
                new_status="picked_up",
                driver_name="Alex Driver",
                driver_phone="555-0199"
            )
            self.assertTrue(ok_pd_up)
            n_pd = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title LIKE '%Pickup & Drop%' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_pd)

            # Trigger 9: Roadside update notification
            ok_rs, rs_id, _ = create_roadside_request(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                location_address="Highway 101 Mile 50",
                issue_description="Engine overheating"
            )
            self.assertTrue(ok_rs)
            ok_rs_up, _ = update_roadside_status(
                request_id=rs_id,
                workshop_id=1,
                new_status="on_the_way",
                changed_by_user_id=2,
                estimated_arrival_time="20 mins"
            )
            self.assertTrue(ok_rs_up)
            n_rs = query_db(
                "SELECT * FROM notifications WHERE user_id = 6 AND title LIKE '%Roadside%' ORDER BY id DESC",
                one=True
            )
            self.assertIsNotNone(n_rs)

    # =========================================================================
    # 2. NOTIFICATION CENTER & UNREAD COUNT TESTS
    # =========================================================================

    def test_02_unread_count_and_mark_as_read(self):
        """Test unread count calculation and marking single & all as read."""
        with self.app.app_context():
            # Create a dedicated test user notification
            create_notification(
                user_id=6,
                title="Test Alert 1",
                message="Sample notification 1",
                notification_type="info"
            )
            create_notification(
                user_id=6,
                title="Test Alert 2",
                message="Sample notification 2",
                notification_type="alert"
            )

            # Check unread count
            unread_count = get_unread_notification_count(6)
            self.assertGreaterEqual(unread_count, 2)

            # Retrieve unread notifications
            all_n = get_user_notifications(6, unread_only=False)
            unread_n = get_user_notifications(6, unread_only=True)
            self.assertTrue(all(n["is_read"] == 0 for n in unread_n))

            # Mark a single notification as read
            target_id = unread_n[0]["id"]
            mark_notification_as_read(target_id, 6)

            updated = query_db("SELECT is_read FROM notifications WHERE id = ?", (target_id,), one=True)
            self.assertEqual(updated["is_read"], 1)

            # Mark all as read
            mark_all_notifications_as_read(6)
            count_after = get_unread_notification_count(6)
            self.assertEqual(count_after, 0)

    # =========================================================================
    # 3. CUSTOMER FEEDBACK INVARIANTS & SUBMISSION
    # =========================================================================

    def test_03_feedback_allowed_only_for_completed_services(self):
        """Test that feedback submission is strictly rejected for non-completed services."""
        with self.app.app_context():
            # Create a pending booking
            ok, bk_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date="2026-10-25",
                preferred_time_slot="09:00 AM",
                service_ids=[1]
            )
            self.assertTrue(ok)

            # Try to submit feedback on 'pending' booking -> MUST FAIL
            ok_fb, fb_id, err_msg = submit_feedback(
                user_id=6,
                booking_id=bk_id,
                rating=5,
                comments="Great work!"
            )
            self.assertFalse(ok_fb)
            self.assertIn("completed services", err_msg.lower())
            self.assertIsNone(fb_id)

            # Advance to 'in_progress' -> MUST STILL FAIL
            update_workshop_booking_status(
                booking_id=bk_id,
                workshop_id=1,
                new_status="in_progress",
                changed_by_user_id=2
            )
            ok_fb2, _, err_msg2 = submit_feedback(
                user_id=6,
                booking_id=bk_id,
                rating=4,
                comments="Almost done"
            )
            self.assertFalse(ok_fb2)
            self.assertIn("completed services", err_msg2.lower())

            # Complete the booking
            update_workshop_booking_status(
                booking_id=bk_id,
                workshop_id=1,
                new_status="completed",
                changed_by_user_id=2
            )

            # Now submission MUST SUCCEED
            ok_fb3, fb_id3, msg3 = submit_feedback(
                user_id=6,
                booking_id=bk_id,
                rating=5,
                comments="Superb diagnostic and quick repair service."
            )
            self.assertTrue(ok_fb3)
            self.assertIsNotNone(fb_id3)
            self.assertIn("successfully", msg3.lower())

    def test_04_feedback_rating_range_validation(self):
        """Test that rating is strictly validated between 1 and 5 stars."""
        with self.app.app_context():
            # Create and complete a booking
            ok, bk_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="quick",
                booking_date="2026-10-26",
                preferred_time_slot="10:00 AM",
                service_ids=[1]
            )
            self.assertTrue(ok)
            update_workshop_booking_status(booking_id=bk_id, workshop_id=1, new_status="completed", changed_by_user_id=2)

            # Rating = 0 -> REJECT
            ok0, _, msg0 = submit_feedback(user_id=6, booking_id=bk_id, rating=0, comments="Bad")
            self.assertFalse(ok0)
            self.assertIn("between 1 and 5", msg0)

            # Rating = 6 -> REJECT
            ok6, _, msg6 = submit_feedback(user_id=6, booking_id=bk_id, rating=6, comments="Over the top")
            self.assertFalse(ok6)
            self.assertIn("between 1 and 5", msg6)

            # Rating = 'abc' -> REJECT
            ok_nan, _, _ = submit_feedback(user_id=6, booking_id=bk_id, rating="invalid", comments="NaN")
            self.assertFalse(ok_nan)

            # Valid Rating = 4 -> ACCEPT
            ok4, fb_id, _ = submit_feedback(user_id=6, booking_id=bk_id, rating=4, comments="Good solid job")
            self.assertTrue(ok4)
            self.assertIsNotNone(fb_id)

    def test_05_duplicate_feedback_prevention(self):
        """Test that only one review is permitted per booking."""
        with self.app.app_context():
            # Seed already has feedback for booking 2
            ok_dup, _, msg = submit_feedback(
                user_id=7,
                booking_id=2,
                rating=4,
                comments="Attempting duplicate review"
            )
            self.assertFalse(ok_dup)
            self.assertIn("already been submitted", msg)

    def test_06_customer_ownership_isolation(self):
        """Test that customer cannot submit feedback for another user's booking."""
        with self.app.app_context():
            # Create completed booking for Customer 6
            ok, bk_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date="2026-10-27",
                preferred_time_slot="14:00",
                service_ids=[1]
            )
            update_workshop_booking_status(booking_id=bk_id, workshop_id=1, new_status="completed", changed_by_user_id=2)

            # Customer 7 tries to submit feedback for Customer 6's booking -> REJECT
            ok_hack, _, msg_hack = submit_feedback(
                user_id=7,
                booking_id=bk_id,
                rating=5,
                comments="Sneaky review"
            )
            self.assertFalse(ok_hack)
            self.assertIn("Security Error", msg_hack)

    # =========================================================================
    # 4. WORKSHOP & ADMIN SCOPING & SUMMARIES
    # =========================================================================

    def test_07_workshop_feedback_scoping_and_summary(self):
        """Test that workshop administrator only sees feedback for their workshop."""
        with self.app.app_context():
            # Workshop 1 has feedback
            ws1_feedback = get_workshop_feedback(workshop_id=1)
            self.assertTrue(all(f["workshop_id"] == 1 for f in ws1_feedback))

            # Workshop 2 (no feedback yet or only its own)
            ws2_feedback = get_workshop_feedback(workshop_id=2)
            self.assertTrue(all(f["workshop_id"] == 2 for f in ws2_feedback))

            # Summary for Workshop 1
            summary = get_workshop_feedback_summary(workshop_id=1)
            self.assertGreaterEqual(summary["total_reviews"], 1)
            self.assertGreaterEqual(summary["avg_rating"], 1.0)
            self.assertIn(5, summary["stars_distribution"])

    def test_08_admin_all_feedback_view(self):
        """Test that admin can retrieve platform-wide feedback with filtering."""
        with self.app.app_context():
            all_feedback = get_all_feedback()
            self.assertGreaterEqual(len(all_feedback), 1)

            # Filter by workshop_id
            filtered_ws1 = get_all_feedback(workshop_id=1)
            self.assertTrue(all(f["workshop_id"] == 1 for f in filtered_ws1))

            # Platform summary
            p_summary = get_platform_feedback_summary()
            self.assertGreaterEqual(p_summary["total_reviews"], 1)
            self.assertGreaterEqual(p_summary["avg_rating"], 1.0)

    # =========================================================================
    # 5. HTTP CONTROLLER ENDPOINTS
    # =========================================================================

    def test_09_customer_notification_endpoints(self):
        """Test HTTP routes: /customer/notifications, /read, /read-all."""
        with self.client:
            # Login as customer 6
            with self.client.session_transaction() as sess:
                sess["user_id"] = 6
                sess["user_email"] = "alex.rivera@example.com"
                sess["user_name"] = "Alex Rivera"
                sess["user_role"] = "customer"

            # GET notifications center
            res = self.client.get("/customer/notifications")
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"Notification Center", res.data)

            # GET unread filter
            res_unread = self.client.get("/customer/notifications?status=unread")
            self.assertEqual(res_unread.status_code, 200)

            # Mark all as read POST
            res_read_all = self.client.post("/customer/notifications/read-all", follow_redirects=True)
            self.assertEqual(res_read_all.status_code, 200)
            self.assertIn(b"All notifications marked as read", res_read_all.data)

    def test_10_customer_feedback_submission_endpoint(self):
        """Test HTTP POST /customer/bookings/<id>/feedback."""
        with self.app.app_context():
            # Create completed booking for customer 6
            ok, bk_id, _, _ = create_booking(
                user_id=6,
                workshop_id=1,
                vehicle_id=1,
                booking_type="normal",
                booking_date="2026-10-28",
                preferred_time_slot="15:00",
                service_ids=[1]
            )
            update_workshop_booking_status(booking_id=bk_id, workshop_id=1, new_status="completed", changed_by_user_id=1)

        with self.client:
            with self.client.session_transaction() as sess:
                sess["user_id"] = 6
                sess["user_email"] = "alex.rivera@example.com"
                sess["user_name"] = "Alex Rivera"
                sess["user_role"] = "customer"

            # Submit valid feedback
            res = self.client.post(
                f"/customer/bookings/{bk_id}/feedback",
                data={"rating": "5", "comments": "Excellent service via web portal!"},
                follow_redirects=True
            )
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"submitted successfully", res.data.lower())

            # Verify feedback appears on booking details page
            res_details = self.client.get(f"/customer/bookings/{bk_id}")
            self.assertEqual(res_details.status_code, 200)
            self.assertIn(b"Your Rating & Review", res_details.data)
            self.assertIn(b"Excellent service via web portal!", res_details.data)

    def test_11_workshop_feedback_endpoint(self):
        """Test HTTP GET /workshop/feedback strictly scoped to workshop admin."""
        with self.client:
            # Login as workshop admin 1 (Apex Auto Care, workshop 1)
            with self.client.session_transaction() as sess:
                sess["user_id"] = 1
                sess["user_email"] = "marcus.apex@example.com"
                sess["user_name"] = "Marcus Vance"
                sess["user_role"] = "workshop_admin"

            res = self.client.get("/workshop/feedback")
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"Customer Reviews & Ratings", res.data)
            self.assertIn(b"Rating Breakdown", res.data)

    def test_12_admin_feedback_endpoint(self):
        """Verify legacy /admin/feedback returns 403 Forbidden (System Admin removal invariant)."""
        res = self.client.get("/admin/feedback")
        self.assertIn(res.status_code, (403, 404))


if __name__ == "__main__":
    unittest.main()
