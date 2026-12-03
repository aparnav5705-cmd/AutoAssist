"""
Automated Test Suite for AutoAssist Phase 6: Mechanic Assignment and Service Tracking.
Covers:
1. Mechanic assignment validations:
   - Cross-workshop mechanic assignment rejected (Mechanic must belong to same workshop).
   - Inactive mechanic assignment rejected (employment_status == 'inactive').
   - Busy / unavailable mechanic assignment rejected (availability_status == 'busy' or is_available == 0).
   - Cross-workshop booking access rejected (Booking must belong to administrator's workshop).
   - Assigning to completed / cancelled / rejected bookings rejected.
2. Mechanic assignment success:
   - Available mechanic assigned to booking.
   - Mechanic availability changes to 'busy' and is_available = 0.
   - Entry created in mechanic_assignments with status 'assigned'.
   - Booking status advances to 'assigned'.
   - Service status history recorded.
   - Customer notification dispatched.
3. Mechanic reassignment (changing mechanic):
   - Previous mechanic released to 'available' / is_available = 1 (if no other active jobs).
   - Previous assignment marked 'reassigned'.
   - New mechanic assigned and marked 'busy'.
   - Updated service_status_history entry.
4. Workshop mechanic availability view:
   - Active mechanics returned with workload count and availability indicators.
5. Service status tracking & lifecycle progression:
   - Booking (pending) -> Confirmed -> Assigned -> In Progress (mechanic assignment marked 'working') -> Completed.
   - Status history timeline accumulates every state change with actor, notes, timestamp.
   - Automatic write to vehicle_service_history upon completion (odometer, summary, final cost).
   - Mechanic automatically freed upon completion or cancellation.
6. Customer service tracking visibility:
   - Customer view returns booking status, assigned technician details (name, specialization, phone).
   - Practical progress percentage calculated (0% to 100%) without GPS simulation.
   - Estimated completion time clearly displayed.
"""

import unittest
from pathlib import Path
from datetime import date, timedelta

from app import create_app
from database import init_db, query_db, execute_db
from seed import seed_database
from services.booking_service import (
    create_booking,
    get_customer_booking_details,
    get_workshop_booking_details,
    get_workshop_mechanics_availability,
    assign_mechanic_to_booking,
    update_workshop_booking_status,
    calculate_booking_progress,
    cancel_customer_booking
)

class TestMechanicAssignmentTracking(unittest.TestCase):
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
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.client = self.app.test_client()

    def tearDown(self):
        self.app_context.pop()

    # --- 1. Mechanic Assignment Validations ---

    def test_assign_mechanic_cross_workshop_rejected(self):
        """Mechanic from Workshop 2 cannot be assigned to Workshop 1 booking."""
        booking = query_db("SELECT id, workshop_id FROM bookings WHERE workshop_id = 1", one=True)
        self.assertIsNotNone(booking)

        # Carlos Ramos (ID 2 in mechanics table) belongs to Workshop 2 (Precision Auto)
        w2_mechanic = query_db("SELECT id, name, workshop_id FROM mechanics WHERE workshop_id = 2", one=True)
        self.assertIsNotNone(w2_mechanic)
        self.assertNotEqual(w2_mechanic["workshop_id"], booking["workshop_id"])

        ok, msg = assign_mechanic_to_booking(
            booking_id=booking["id"],
            workshop_id=1,
            mechanic_id=w2_mechanic["id"],
            changed_by_user_id=2  # Workshop 1 owner (Marcus)
        )
        self.assertFalse(ok)
        self.assertIn("does not belong to this workshop", msg.lower())

    def test_assign_inactive_mechanic_rejected(self):
        """Inactive technician cannot be assigned to a booking."""
        booking = query_db("SELECT id FROM bookings WHERE workshop_id = 1 AND status != 'completed'", one=True)
        self.assertIsNotNone(booking)

        # Create an inactive mechanic in Workshop 1
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                     availability_status, employment_status, is_available)
               VALUES (1, 'Retired Tech', '9876543299', 'retired@test.com', 'Suspension', 20, 'available', 'inactive', 0)"""
        )
        inactive_mech_id = cur.lastrowid

        ok, msg = assign_mechanic_to_booking(
            booking_id=booking["id"],
            workshop_id=1,
            mechanic_id=inactive_mech_id,
            changed_by_user_id=2
        )
        self.assertFalse(ok)
        self.assertIn("inactive", msg.lower())

    def test_assign_busy_mechanic_rejected(self):
        """Unavailable / busy mechanic cannot be assigned to another booking."""
        booking = query_db("SELECT id FROM bookings WHERE workshop_id = 1 AND status != 'completed'", one=True)
        self.assertIsNotNone(booking)

        # Create a busy mechanic in Workshop 1
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                     availability_status, employment_status, is_available)
               VALUES (1, 'Busy Tech', '9876543298', 'busy@test.com', 'Electrical', 8, 'busy', 'active', 0)"""
        )
        busy_mech_id = cur.lastrowid

        ok, msg = assign_mechanic_to_booking(
            booking_id=booking["id"],
            workshop_id=1,
            mechanic_id=busy_mech_id,
            changed_by_user_id=2
        )
        self.assertFalse(ok)
        self.assertIn("busy", msg.lower())

    def test_assign_mechanic_to_unauthorized_booking_rejected(self):
        """Workshop 1 admin cannot assign mechanics to Workshop 2 booking."""
        # Insert a booking for Workshop 2
        future_date = (date.today() + timedelta(days=5)).isoformat()
        cur = execute_db(
            """INSERT INTO bookings (booking_number, user_id, workshop_id, vehicle_id, booking_date, preferred_time_slot, status, total_estimated_cost)
               VALUES ('BK-TEST-W2', 6, 2, 1, ?, '10:00 AM', 'pending', 150.00)""",
            (future_date,)
        )
        w2_booking_id = cur.lastrowid

        w1_mechanic = query_db("SELECT id FROM mechanics WHERE workshop_id = 1", one=True)
        self.assertIsNotNone(w1_mechanic)

        ok, msg = assign_mechanic_to_booking(
            booking_id=w2_booking_id,
            workshop_id=1,  # Attempting from workshop 1
            mechanic_id=w1_mechanic["id"],
            changed_by_user_id=2
        )
        self.assertFalse(ok)
        self.assertIn("not found or unauthorized", msg.lower())

    def test_assign_mechanic_to_completed_booking_rejected(self):
        """Cannot assign a technician to an already completed booking."""
        completed_booking = query_db("SELECT id FROM bookings WHERE status = 'completed' AND workshop_id = 1", one=True)
        self.assertIsNotNone(completed_booking)

        # Create an available mechanic in Workshop 1
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                     availability_status, employment_status, is_available)
               VALUES (1, 'Avail Tech Test', '9876543297', 'avail@test.com', 'Brakes', 5, 'available', 'active', 1)"""
        )
        mech_id = cur.lastrowid

        ok, msg = assign_mechanic_to_booking(
            booking_id=completed_booking["id"],
            workshop_id=1,
            mechanic_id=mech_id,
            changed_by_user_id=2
        )
        self.assertFalse(ok)
        self.assertIn("cannot assign mechanic to a booking in 'completed' state", msg.lower())

    # --- 2. Successful Mechanic Assignment ---

    def test_assign_mechanic_success_lifecycle(self):
        """
        Verify successful technician assignment:
        - Mechanic availability transitions to 'busy' and is_available = 0
        - Mechanic assignment record created
        - Booking assigned_mechanic_id updated and status advances to 'assigned'
        - Service status history recorded
        - Customer notification created
        """
        # Create fresh booking for Emily Watson (user_id=6, vehicle_id=1)
        tomorrow = (date.today() + timedelta(days=2)).isoformat()
        ok_create, booking_id, bnum, _ = create_booking(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            service_ids=[1],
            booking_type="normal",
            booking_date=tomorrow,
            preferred_time_slot="10:00 - 12:00",
            service_description="Brake check and pad replacement"
        )
        self.assertTrue(ok_create)

        # Create an available technician for Workshop 1
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Test Master David', '9876543211', 'david.test@apex.com', 'Brakes', 10, 'available', 'active', 1)"""
        )
        mech_id = cur.lastrowid

        # Assign mechanic
        ok_assign, msg_assign = assign_mechanic_to_booking(
            booking_id=booking_id,
            workshop_id=1,
            mechanic_id=mech_id,
            changed_by_user_id=2,
            notes="Assigning master brake specialist",
            estimated_completion_time=f"{tomorrow} 12:30 PM"
        )
        self.assertTrue(ok_assign, msg_assign)

        # Verify mechanic state updated to busy
        mech_after = query_db("SELECT * FROM mechanics WHERE id = ?", (mech_id,), one=True)
        self.assertEqual(mech_after["availability_status"], "busy")
        self.assertEqual(mech_after["is_available"], 0)

        # Verify booking status transitioned to 'assigned'
        bk_after = query_db("SELECT * FROM bookings WHERE id = ?", (booking_id,), one=True)
        self.assertEqual(bk_after["status"], "assigned")
        self.assertEqual(bk_after["assigned_mechanic_id"], mech_id)
        self.assertEqual(bk_after["estimated_completion_time"], f"{tomorrow} 12:30 PM")

        # Verify assignment record in mechanic_assignments
        assignment = query_db(
            "SELECT * FROM mechanic_assignments WHERE booking_id = ? AND mechanic_id = ?",
            (booking_id, mech_id),
            one=True
        )
        self.assertIsNotNone(assignment)
        self.assertEqual(assignment["status"], "assigned")
        self.assertIn("Assigning master brake specialist", assignment["notes"])

        # Verify service_status_history entry
        hist = query_db(
            "SELECT * FROM service_status_history WHERE booking_id = ? ORDER BY id DESC",
            (booking_id,),
            one=True
        )
        self.assertIsNotNone(hist)
        self.assertEqual(hist["status"], "assigned")
        self.assertIn("Test Master David", hist["notes"])

        # Verify customer notification
        notif = query_db(
            "SELECT * FROM notifications WHERE user_id = 6 ORDER BY id DESC",
            one=True
        )
        self.assertIsNotNone(notif)
        self.assertIn("Technician Assigned", notif["title"])
        self.assertIn("Test Master David", notif["message"])

    # --- 3. Mechanic Reassignment (Change Mechanic) ---

    def test_reassign_mechanic_frees_previous_technician(self):
        """
        Verify that changing assigned technician frees the previous mechanic
        and correctly establishes the new technician assignment.
        """
        # Create 2 fresh available mechanics in Workshop 1
        cur1 = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Tech Alpha', '9876543201', 'alpha@test.com', 'Engines', 6, 'available', 'active', 1)"""
        )
        m1_id = cur1.lastrowid

        cur2 = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Tech Beta', '9876543202', 'beta@test.com', 'Electrical', 5, 'available', 'active', 1)"""
        )
        m2_id = cur2.lastrowid

        # Create booking for Emily
        tomorrow = (date.today() + timedelta(days=3)).isoformat()
        ok_create, booking_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1,
            service_ids=[1], booking_type="normal",
            booking_date=tomorrow, preferred_time_slot="14:00 - 16:00"
        )
        self.assertTrue(ok_create)

        # 1. Assign Tech Alpha
        ok1, msg1 = assign_mechanic_to_booking(
            booking_id=booking_id, workshop_id=1, mechanic_id=m1_id,
            changed_by_user_id=2, notes="First assignment"
        )
        self.assertTrue(ok1, msg1)
        m1_check = query_db("SELECT * FROM mechanics WHERE id = ?", (m1_id,), one=True)
        self.assertEqual(m1_check["availability_status"], "busy")

        # 2. Reassign to Tech Beta
        ok2, msg2 = assign_mechanic_to_booking(
            booking_id=booking_id, workshop_id=1, mechanic_id=m2_id,
            changed_by_user_id=2, notes="Switched to Tech Beta due to scheduling"
        )
        self.assertTrue(ok2, msg2)

        # 3. Verify Tech Alpha is now FREE
        m1_freed = query_db("SELECT * FROM mechanics WHERE id = ?", (m1_id,), one=True)
        self.assertEqual(m1_freed["availability_status"], "available")
        self.assertEqual(m1_freed["is_available"], 1)

        # 4. Verify previous assignment marked 'reassigned'
        old_assignment = query_db(
            "SELECT * FROM mechanic_assignments WHERE booking_id = ? AND mechanic_id = ?",
            (booking_id, m1_id),
            one=True
        )
        self.assertEqual(old_assignment["status"], "reassigned")

        # 5. Verify Tech Beta is now BUSY and booking assigned to Tech Beta
        m2_busy = query_db("SELECT * FROM mechanics WHERE id = ?", (m2_id,), one=True)
        self.assertEqual(m2_busy["availability_status"], "busy")
        self.assertEqual(m2_busy["is_available"], 0)

        bk = query_db("SELECT assigned_mechanic_id FROM bookings WHERE id = ?", (booking_id,), one=True)
        self.assertEqual(bk["assigned_mechanic_id"], m2_id)

    # --- 4. Workshop Mechanic Availability Service ---

    def test_get_workshop_mechanics_availability(self):
        """Verify workshop mechanics availability summary with live workload counts."""
        mechs = get_workshop_mechanics_availability(workshop_id=1)
        self.assertIsInstance(mechs, list)
        self.assertGreater(len(mechs), 0)

        first = mechs[0]
        self.assertIn("id", first)
        self.assertIn("name", first)
        self.assertIn("availability_status", first)
        self.assertIn("is_available", first)
        self.assertIn("active_jobs_count", first)

    # --- 5. Complete Service Lifecycle Progression & History ---

    def test_full_service_execution_lifecycle_and_tracking(self):
        """
        Verify the exact prompt-specified sequence:
        Booking -> Mechanic Assignment -> Service Started -> Service In Progress -> Service Completed -> Service History.
        """
        # Step A: Booking creation
        target_date = (date.today() + timedelta(days=4)).isoformat()
        ok_book, booking_id, bnum, _ = create_booking(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            service_ids=[1, 2],
            booking_type="normal",
            booking_date=target_date,
            preferred_time_slot="09:00 - 11:00",
            service_description="Comprehensive engine and brake servicing"
        )
        self.assertTrue(ok_book)

        # Step B: Mechanic Assignment
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Lead Engineer John', '9876543209', 'john.eng@test.com', 'Master Tech', 12, 'available', 'active', 1)"""
        )
        mech_id = cur.lastrowid

        ok_assign, _ = assign_mechanic_to_booking(
            booking_id=booking_id,
            workshop_id=1,
            mechanic_id=mech_id,
            changed_by_user_id=2,
            notes="Assigned lead specialist",
            estimated_completion_time=f"{target_date} 13:00"
        )
        self.assertTrue(ok_assign)

        bk_assigned = query_db("SELECT * FROM bookings WHERE id = ?", (booking_id,), one=True)
        self.assertEqual(bk_assigned["status"], "assigned")

        # Step C & D: Service Started & In Progress
        ok_prog, msg_prog = update_workshop_booking_status(
            booking_id=booking_id,
            workshop_id=1,
            new_status="in_progress",
            changed_by_user_id=2,
            notes="Service commenced on inspection bay 3",
            estimated_completion_time=f"{target_date} 13:30"
        )
        self.assertTrue(ok_prog, msg_prog)

        # Verify mechanic assignment is now 'working'
        assignment = query_db(
            "SELECT * FROM mechanic_assignments WHERE booking_id = ? AND mechanic_id = ?",
            (booking_id, mech_id),
            one=True
        )
        self.assertEqual(assignment["status"], "working")

        # Step E: Service Completed
        ok_comp, msg_comp = update_workshop_booking_status(
            booking_id=booking_id,
            workshop_id=1,
            new_status="completed",
            changed_by_user_id=2,
            notes="All servicing successfully executed. Tested and road-ready.",
            final_amount=2450.00
        )
        self.assertTrue(ok_comp, msg_comp)

        # Step F: Verify Mechanic is freed
        mech_freed = query_db("SELECT * FROM mechanics WHERE id = ?", (mech_id,), one=True)
        self.assertEqual(mech_freed["availability_status"], "available")
        self.assertEqual(mech_freed["is_available"], 1)

        # Assignment marked 'completed'
        assignment_done = query_db(
            "SELECT * FROM mechanic_assignments WHERE booking_id = ? AND mechanic_id = ?",
            (booking_id, mech_id),
            one=True
        )
        self.assertEqual(assignment_done["status"], "completed")
        self.assertIsNotNone(assignment_done["completed_at"])

        # Step G: Verify Vehicle Service History automatically recorded
        history_entry = query_db(
            "SELECT * FROM vehicle_service_history WHERE booking_id = ? AND vehicle_id = 1",
            (booking_id,),
            one=True
        )
        self.assertIsNotNone(history_entry)
        self.assertEqual(float(history_entry["total_cost"]), 2450.00)
        self.assertIn("Comprehensive engine and brake servicing", history_entry["summary"])

        # Step H: Verify service_status_history has recorded all transitions
        status_steps = query_db(
            "SELECT status, notes FROM service_status_history WHERE booking_id = ? ORDER BY id ASC",
            (booking_id,)
        )
        step_names = [s["status"] for s in status_steps]
        self.assertIn("pending", step_names)
        self.assertIn("assigned", step_names)
        self.assertIn("in_progress", step_names)
        self.assertIn("completed", step_names)

    # --- 6. Practical Database-Based Service Tracking & Progress Calculation ---

    def test_calculate_booking_progress_milestones(self):
        """Verify calculated milestone progress for each lifecycle stage."""
        p_pending = calculate_booking_progress("pending")
        self.assertEqual(p_pending["percentage"], 15)
        self.assertEqual(p_pending["step"], 1)

        p_confirmed = calculate_booking_progress("confirmed")
        self.assertEqual(p_confirmed["percentage"], 30)
        self.assertEqual(p_confirmed["step"], 2)

        p_assigned = calculate_booking_progress("assigned")
        self.assertEqual(p_assigned["percentage"], 50)
        self.assertEqual(p_assigned["step"], 3)

        p_progress = calculate_booking_progress("in_progress")
        self.assertEqual(p_progress["percentage"], 75)
        self.assertEqual(p_progress["step"], 4)

        p_completed = calculate_booking_progress("completed")
        self.assertEqual(p_completed["percentage"], 85)
        self.assertEqual(p_completed["step"], 5)

        p_ready = calculate_booking_progress("ready_for_pickup")
        self.assertEqual(p_ready["percentage"], 95)

        p_closed = calculate_booking_progress("closed")
        self.assertEqual(p_closed["percentage"], 100)
        self.assertEqual(p_closed["step"], 6)

        p_cancelled = calculate_booking_progress("cancelled")
        self.assertEqual(p_cancelled["percentage"], 0)
        self.assertTrue(p_cancelled["is_terminal"])

    def test_customer_view_service_tracking_details(self):
        """
        Customer can view:
        - booking status
        - assigned mechanic specifications
        - service progress percentage
        - estimated completion time
        - complete status timeline
        """
        target_date = (date.today() + timedelta(days=5)).isoformat()
        ok_create, booking_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1],
            booking_type="normal", booking_date=target_date, preferred_time_slot="10:00 - 12:00"
        )
        self.assertTrue(ok_create)

        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Master Dave', '9876543208', 'dave@test.com', 'Diagnostics', 10, 'available', 'active', 1)"""
        )
        m_id = cur.lastrowid
        ok_assign, _ = assign_mechanic_to_booking(
            booking_id=booking_id, workshop_id=1, mechanic_id=m_id,
            changed_by_user_id=2, estimated_completion_time=f"{target_date} 11:45 AM"
        )
        self.assertTrue(ok_assign)

        update_workshop_booking_status(
            booking_id=booking_id, workshop_id=1, new_status="in_progress",
            changed_by_user_id=2, notes="Diagnostics in progress"
        )

        # Fetch customer details for user 6
        details = get_customer_booking_details(booking_id=booking_id, user_id=6)
        self.assertIsNotNone(details)
        self.assertEqual(details["status"], "in_progress")
        self.assertEqual(details["assigned_mechanic_name"], "Master Dave")
        self.assertEqual(details["assigned_mechanic_specialization"], "Diagnostics")
        self.assertEqual(details["estimated_completion_time"], f"{target_date} 11:45 AM")

        # Progress calculation
        self.assertIn("progress", details)
        self.assertEqual(details["progress"]["percentage"], 75)
        self.assertEqual(details["progress"]["label"], "Service In Progress")

        # Status history presence
        self.assertIn("status_history", details)
        self.assertGreaterEqual(len(details["status_history"]), 3)

    # --- 7. Cancellation Frees Assigned Mechanic ---

    def test_cancelling_booking_frees_assigned_mechanic(self):
        """Cancelling an assigned booking automatically frees the technician."""
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Tech Charlie', '9876543207', 'charlie@test.com', 'Tuning', 4, 'available', 'active', 1)"""
        )
        c_id = cur.lastrowid

        target_date = (date.today() + timedelta(days=6)).isoformat()
        ok_create, booking_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1],
            booking_type="normal", booking_date=target_date, preferred_time_slot="14:00 - 16:00"
        )
        self.assertTrue(ok_create)

        ok_assign, _ = assign_mechanic_to_booking(
            booking_id=booking_id, workshop_id=1, mechanic_id=c_id, changed_by_user_id=2
        )
        self.assertTrue(ok_assign)

        # Check mechanic busy
        m_busy = query_db("SELECT * FROM mechanics WHERE id = ?", (c_id,), one=True)
        self.assertEqual(m_busy["availability_status"], "busy")

        # Cancel booking as customer
        ok_cancel, _ = cancel_customer_booking(booking_id=booking_id, user_id=6, cancellation_reason="Need to reschedule")
        self.assertTrue(ok_cancel)

        # Verify mechanic is now available
        m_free = query_db("SELECT * FROM mechanics WHERE id = ?", (c_id,), one=True)
        self.assertEqual(m_free["availability_status"], "available")
        self.assertEqual(m_free["is_available"], 1)

    # --- 8. HTTP Controller Endpoint Tests ---

    def test_http_workshop_assign_mechanic_endpoint(self):
        """Workshop admin can assign mechanic via POST /workshop/bookings/<id>/assign-mechanic."""
        # Login as Marcus Vance (Workshop 1 owner, user_id=2)
        login_res = self.client.post("/auth/login", data={
            "email": "marcus@apexgarage.com",
            "password": "Workshop@123"
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)

        # Create booking for Workshop 1
        target_date = (date.today() + timedelta(days=7)).isoformat()
        ok_create, booking_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1],
            booking_type="normal", booking_date=target_date, preferred_time_slot="10:00 - 12:00"
        )
        self.assertTrue(ok_create)

        # Create available mechanic
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'HTTP Tech', '9876543206', 'http.tech@test.com', 'General', 5, 'available', 'active', 1)"""
        )
        m_id = cur.lastrowid

        # Post assignment
        assign_res = self.client.post(f"/workshop/bookings/{booking_id}/assign-mechanic", data={
            "mechanic_id": str(m_id),
            "assignment_notes": "Assigned via HTTP controller test",
            "estimated_completion_time": f"{target_date} 14:00"
        }, follow_redirects=True)
        self.assertEqual(assign_res.status_code, 200)
        self.assertIn(b"Assigned", assign_res.data)

        # Verify database record
        bk = query_db("SELECT * FROM bookings WHERE id = ?", (booking_id,), one=True)
        self.assertEqual(bk["assigned_mechanic_id"], m_id)
        self.assertEqual(bk["status"], "assigned")

    def test_http_customer_booking_details_shows_tracking(self):
        """Customer details page renders progress bar, milestone, and assigned technician."""
        # Login as Emily Watson (user_id=6)
        login_res = self.client.post("/auth/login", data={
            "email": "emily.watson@gmail.com",
            "password": "Customer@123"
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)

        target_date = (date.today() + timedelta(days=8)).isoformat()
        ok_create, booking_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1],
            booking_type="normal", booking_date=target_date, preferred_time_slot="11:00 - 13:00"
        )
        self.assertTrue(ok_create)

        res = self.client.get(f"/customer/bookings/{booking_id}")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Progress", res.data)
        self.assertIn(b"Timeline", res.data)


if __name__ == "__main__":
    unittest.main()
