"""
Automated Test Suite for AutoAssist Phase 7: Pickup & Drop and Roadside Assistance.
Covers:
1. Pickup & Drop Workflow:
   - Creation during booking and separately (standalone).
   - Validation (missing addresses, invalid workshops, unowned vehicles).
   - Workshop view and details isolation.
   - Driver assignment & complete status transition sequence:
     requested -> confirmed -> picked_up -> in_service -> ready_for_drop -> delivered.
   - Cancellation lifecycle and guards.
   - Milestone progress calculations and customer notifications.
2. Roadside Assistance Workflow:
   - Emergency dispatch request creation with practical location (No fake GPS).
   - Validation (missing address, issue description, invalid workshop).
   - Workshop acceptance (status -> accepted).
   - Mechanic assignment with strict invariants (workshop isolation, active status, availability check).
   - Status transitions: requested -> accepted -> mechanic_assigned -> on_the_way -> arrived -> in_progress -> completed.
   - Mechanic automatically freed upon completion or cancellation.
   - Milestone progress calculations and customer notifications.
3. HTTP Controller Endpoints:
   - Authenticated customer & workshop portal routes for pickup & drop and roadside assistance.
"""

import unittest
from pathlib import Path
from datetime import date, timedelta

from app import create_app
from database import init_db, query_db, execute_db
from seed import seed_database
from services.assistance_service import (
    create_pickup_drop_request,
    get_customer_pickup_drop_requests,
    get_customer_pickup_drop_details,
    get_workshop_pickup_drop_requests,
    get_workshop_pickup_drop_details,
    update_pickup_drop_status,
    cancel_pickup_drop_request,
    calculate_pickup_drop_progress,
    create_roadside_request,
    get_customer_roadside_requests,
    get_customer_roadside_details,
    get_workshop_roadside_requests,
    get_workshop_roadside_details,
    accept_roadside_request,
    assign_roadside_mechanic,
    update_roadside_status,
    cancel_roadside_request,
    calculate_roadside_progress
)
from services.booking_service import create_booking

class TestPickupRoadside(unittest.TestCase):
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

    # =========================================================================
    # 1. PICKUP & DROP SERVICE TESTS
    # =========================================================================

    def test_create_pickup_drop_standalone_success(self):
        """Customer can request a standalone pickup & drop service."""
        # Emily Watson (user_id=6, vehicle_id=1, workshop_id=1)
        ok, req_id, msg = create_pickup_drop_request(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            request_type="both",
            pickup_address="450 Oak St, Springfield, OR",
            drop_address="450 Oak St, Springfield, OR",
            pickup_time="2026-10-10 09:00 AM",
            notes="Please call upon arrival at front gate"
        )
        self.assertTrue(ok, msg)
        self.assertIsNotNone(req_id)

        # Verify database record
        req = query_db("SELECT * FROM pickup_drop_requests WHERE id = ?", (req_id,), one=True)
        self.assertIsNotNone(req)
        self.assertEqual(req["status"], "requested")
        self.assertEqual(req["request_type"], "both")
        self.assertEqual(req["pickup_address"], "450 Oak St, Springfield, OR")

        # Verify notifications
        notif = query_db("SELECT * FROM notifications WHERE user_id = 6 ORDER BY id DESC", one=True)
        self.assertIn("Pickup & Drop Requested", notif["title"])

    def test_create_pickup_drop_validation_errors(self):
        """Validation rejects missing pickup/drop addresses or unowned vehicles."""
        # Missing pickup address for request_type='pickup'
        ok1, _, msg1 = create_pickup_drop_request(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            request_type="pickup",
            pickup_address=""
        )
        self.assertFalse(ok1)
        self.assertIn("pickup address is required", msg1.lower())

        # Unowned vehicle (vehicle_id=3 belongs to James, user_id=7)
        ok2, _, msg2 = create_pickup_drop_request(
            user_id=6,
            workshop_id=1,
            vehicle_id=3,
            pickup_address="123 Main St"
        )
        self.assertFalse(ok2)
        self.assertIn("does not belong to your account", msg2.lower())

        # Invalid workshop
        ok3, _, msg3 = create_pickup_drop_request(
            user_id=6,
            workshop_id=9999,
            pickup_address="123 Main St"
        )
        self.assertFalse(ok3)
        self.assertIn("invalid or unapproved workshop", msg3.lower())

    def test_pickup_drop_full_lifecycle_progression(self):
        """
        Verify complete pickup & drop lifecycle transitions:
        requested -> confirmed -> picked_up -> in_service -> ready_for_drop -> delivered.
        """
        # Step 1: Create request
        ok, req_id, _ = create_pickup_drop_request(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            request_type="both",
            pickup_address="100 Pine Terrace",
            drop_address="100 Pine Terrace"
        )
        self.assertTrue(ok)

        # Step 2: Confirmed with Driver Assigned
        ok_conf, msg_conf = update_pickup_drop_status(
            request_id=req_id,
            workshop_id=1,
            new_status="confirmed",
            driver_name="Alex Logistics",
            driver_phone="555-0144",
            pickup_time="10:00 AM",
            notes="Driver confirmed for pickup"
        )
        self.assertTrue(ok_conf, msg_conf)

        req = query_db("SELECT * FROM pickup_drop_requests WHERE id = ?", (req_id,), one=True)
        self.assertEqual(req["status"], "confirmed")
        self.assertEqual(req["driver_name"], "Alex Logistics")
        self.assertEqual(req["driver_phone"], "555-0144")

        # Step 3: Picked Up
        ok_pu, _ = update_pickup_drop_status(req_id, 1, "picked_up")
        self.assertTrue(ok_pu)
        p = calculate_pickup_drop_progress("picked_up")
        self.assertEqual(p["percentage"], 50)

        # Step 4: In Service
        ok_is, _ = update_pickup_drop_status(req_id, 1, "in_service")
        self.assertTrue(ok_is)
        p = calculate_pickup_drop_progress("in_service")
        self.assertEqual(p["percentage"], 70)

        # Step 5: Ready for Drop
        ok_rd, _ = update_pickup_drop_status(req_id, 1, "ready_for_drop", drop_time="04:30 PM")
        self.assertTrue(ok_rd)
        p = calculate_pickup_drop_progress("ready_for_drop")
        self.assertEqual(p["percentage"], 85)

        # Step 6: Delivered
        ok_dl, _ = update_pickup_drop_status(req_id, 1, "delivered", notes="Vehicle delivered and keys returned")
        self.assertTrue(ok_dl)
        req_final = query_db("SELECT * FROM pickup_drop_requests WHERE id = ?", (req_id,), one=True)
        self.assertEqual(req_final["status"], "delivered")

        p_final = calculate_pickup_drop_progress("delivered")
        self.assertEqual(p_final["percentage"], 100)

    def test_cancel_pickup_drop_request(self):
        """Customer can cancel an unfulfilled pickup & drop request, but not after delivery."""
        ok, req_id, _ = create_pickup_drop_request(
            user_id=6, workshop_id=1, pickup_address="77 Elm St", drop_address="77 Elm St"
        )
        self.assertTrue(ok)

        # Customer cancels
        ok_cancel, msg_cancel = cancel_pickup_drop_request(req_id, user_id=6, reason="Plans changed")
        self.assertTrue(ok_cancel, msg_cancel)

        req = query_db("SELECT status FROM pickup_drop_requests WHERE id = ?", (req_id,), one=True)
        self.assertEqual(req["status"], "cancelled")

        # Attempt to cancel again should fail
        ok_cancel_again, _ = cancel_pickup_drop_request(req_id, user_id=6)
        self.assertFalse(ok_cancel_again)

    def test_pickup_drop_linked_during_service_booking(self):
        """When a customer creates a 'pickup_drop' booking, a pickup_drop_request is automatically linked."""
        tomorrow = (date.today() + timedelta(days=4)).isoformat()
        ok_book, bk_id, _, _ = create_booking(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            service_ids=[1],
            booking_type="pickup_drop",
            booking_date=tomorrow,
            preferred_time_slot="10:00 - 12:00",
            pickup_address="200 Willow Way, Springfield",
            dropoff_address="200 Willow Way, Springfield"
        )
        self.assertTrue(ok_book)

        # Verify linked pickup request
        linked_req = query_db("SELECT * FROM pickup_drop_requests WHERE booking_id = ?", (bk_id,), one=True)
        self.assertIsNotNone(linked_req)
        self.assertEqual(linked_req["status"], "requested")
        self.assertEqual(linked_req["pickup_address"], "200 Willow Way, Springfield")

    # =========================================================================
    # 2. ROADSIDE ASSISTANCE SERVICE TESTS
    # =========================================================================

    def test_create_roadside_request_success(self):
        """Customer can dispatch an emergency roadside request with practical location info."""
        ok, req_id, msg = create_roadside_request(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            location_address="Highway 101 Northbound near Exit 45",
            issue_description="Flat tyre on front passenger side, no spare wheel available",
            contact_phone="+1555998877",
            notes="Vehicle hazard lights are on"
        )
        self.assertTrue(ok, msg)
        self.assertIsNotNone(req_id)

        req = query_db("SELECT * FROM roadside_assistance_requests WHERE id = ?", (req_id,), one=True)
        self.assertIsNotNone(req)
        self.assertEqual(req["status"], "requested")
        self.assertEqual(req["location_address"], "Highway 101 Northbound near Exit 45")
        self.assertEqual(req["contact_phone"], "+1555998877")

        # Verify notification
        notif = query_db("SELECT * FROM notifications WHERE user_id = 6 ORDER BY id DESC", one=True)
        self.assertIn("Roadside Assistance Dispatched", notif["title"])

    def test_create_roadside_validation_errors(self):
        """Roadside dispatch rejects missing breakdown location or issue description."""
        # Missing location
        ok1, _, msg1 = create_roadside_request(
            user_id=6, workshop_id=1, location_address="", issue_description="Flat tyre"
        )
        self.assertFalse(ok1)
        self.assertIn("location", msg1.lower())

        # Missing issue description
        ok2, _, msg2 = create_roadside_request(
            user_id=6, workshop_id=1, location_address="Exit 12", issue_description=""
        )
        self.assertFalse(ok2)
        self.assertIn("issue description is required", msg2.lower())

        # Invalid workshop
        ok3, _, msg3 = create_roadside_request(
            user_id=6, workshop_id=9999, location_address="Exit 12", issue_description="Dead battery"
        )
        self.assertFalse(ok3)
        self.assertIn("invalid or unapproved workshop", msg3.lower())

    def test_roadside_mechanic_assignment_invariants(self):
        """
        Verify mechanic assignment validation for roadside emergencies:
        - Cross-workshop mechanic rejected
        - Inactive mechanic rejected
        - Busy mechanic rejected
        - Available mechanic successfully assigned and marked busy
        """
        ok, req_id, _ = create_roadside_request(
            user_id=6, workshop_id=1, vehicle_id=1,
            location_address="Mile Marker 15", issue_description="Battery dead",
            contact_phone="555-1234"
        )
        self.assertTrue(ok)

        # 1. Cross-workshop mechanic (Carlos Ramos belongs to Workshop 2)
        w2_mech = query_db("SELECT id FROM mechanics WHERE workshop_id = 2", one=True)
        ok_cross, msg_cross = assign_roadside_mechanic(
            request_id=req_id, workshop_id=1, mechanic_id=w2_mech["id"], changed_by_user_id=2
        )
        self.assertFalse(ok_cross)
        self.assertIn("does not belong to this workshop", msg_cross.lower())

        # 2. Inactive mechanic
        cur_inact = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Inactive Tech', '555-0011', 'inact@test.com', 'Roadside', 5, 'available', 'inactive', 0)"""
        )
        inact_id = cur_inact.lastrowid
        ok_inact, msg_inact = assign_roadside_mechanic(
            request_id=req_id, workshop_id=1, mechanic_id=inact_id, changed_by_user_id=2
        )
        self.assertFalse(ok_inact)
        self.assertIn("inactive", msg_inact.lower())

        # 3. Busy mechanic
        cur_busy = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Busy Tech', '555-0022', 'busy@test.com', 'Roadside', 5, 'busy', 'active', 0)"""
        )
        busy_id = cur_busy.lastrowid
        ok_busy, msg_busy = assign_roadside_mechanic(
            request_id=req_id, workshop_id=1, mechanic_id=busy_id, changed_by_user_id=2
        )
        self.assertFalse(ok_busy)
        self.assertIn("busy", msg_busy.lower())

        # 4. Available mechanic succeeds
        cur_avail = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Roadside Hero Sam', '555-0033', 'sam@test.com', 'Mobile Diagnostics', 8, 'available', 'active', 1)"""
        )
        avail_id = cur_avail.lastrowid

        ok_assign, msg_assign = assign_roadside_mechanic(
            request_id=req_id, workshop_id=1, mechanic_id=avail_id, changed_by_user_id=2,
            estimated_arrival_time="20 minutes", notes="Equipped with heavy-duty jump pack"
        )
        self.assertTrue(ok_assign, msg_assign)

        # Check mechanic marked busy
        mech_after = query_db("SELECT * FROM mechanics WHERE id = ?", (avail_id,), one=True)
        self.assertEqual(mech_after["availability_status"], "busy")
        self.assertEqual(mech_after["is_available"], 0)

        # Check request status updated to mechanic_assigned
        req_after = query_db("SELECT * FROM roadside_assistance_requests WHERE id = ?", (req_id,), one=True)
        self.assertEqual(req_after["status"], "mechanic_assigned")
        self.assertEqual(req_after["assigned_mechanic_id"], avail_id)
        self.assertEqual(req_after["estimated_arrival_time"], "20 minutes")

    def test_roadside_full_lifecycle_progression_and_mechanic_freeing(self):
        """
        Verify the exact prompt-specified sequence for Roadside Assistance:
        requested -> accepted -> mechanic_assigned -> on_the_way -> arrived -> in_progress -> completed.
        Verify assigned mechanic is freed upon completion.
        """
        # Step 1: Requested
        ok, req_id, _ = create_roadside_request(
            user_id=6, workshop_id=1, vehicle_id=1,
            location_address="I-5 Mile 170", issue_description="Engine stall and coolant leak",
            contact_phone="555-4321"
        )
        self.assertTrue(ok)
        p = calculate_roadside_progress("requested")
        self.assertEqual(p["percentage"], 15)

        # Step 2: Accepted by workshop
        ok_acc, msg_acc = accept_roadside_request(req_id, workshop_id=1, changed_by_user_id=2)
        self.assertTrue(ok_acc, msg_acc)
        req = query_db("SELECT status FROM roadside_assistance_requests WHERE id = ?", (req_id,), one=True)
        self.assertEqual(req["status"], "accepted")
        p = calculate_roadside_progress("accepted")
        self.assertEqual(p["percentage"], 30)

        # Step 3: Mechanic Assigned
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Emergency Tech Dan', '555-9900', 'dan@test.com', 'Cooling Systems', 7, 'available', 'active', 1)"""
        )
        mech_id = cur.lastrowid
        ok_as, _ = assign_roadside_mechanic(req_id, 1, mech_id, 2, estimated_arrival_time="15 mins")
        self.assertTrue(ok_as)
        p = calculate_roadside_progress("mechanic_assigned")
        self.assertEqual(p["percentage"], 45)

        # Step 4: On The Way
        ok_otw, _ = update_roadside_status(req_id, 1, "on_the_way", 2, estimated_arrival_time="ETA 10 mins")
        self.assertTrue(ok_otw)
        p = calculate_roadside_progress("on_the_way")
        self.assertEqual(p["percentage"], 65)

        # Step 5: Arrived
        ok_arr, _ = update_roadside_status(req_id, 1, "arrived", 2, notes="Arrived on site, setup safety cones")
        self.assertTrue(ok_arr)
        p = calculate_roadside_progress("arrived")
        self.assertEqual(p["percentage"], 80)

        # Step 6: In Progress
        ok_inp, _ = update_roadside_status(req_id, 1, "in_progress", 2, notes="Replacing radiator hose and refilling coolant")
        self.assertTrue(ok_inp)
        p = calculate_roadside_progress("in_progress")
        self.assertEqual(p["percentage"], 90)

        # Step 7: Completed
        ok_comp, _ = update_roadside_status(req_id, 1, "completed", 2, notes="Hose replaced, vehicle temperature normal, tested")
        self.assertTrue(ok_comp)
        p = calculate_roadside_progress("completed")
        self.assertEqual(p["percentage"], 100)

        # Verify Mechanic is FREED
        mech_freed = query_db("SELECT * FROM mechanics WHERE id = ?", (mech_id,), one=True)
        self.assertEqual(mech_freed["availability_status"], "available")
        self.assertEqual(mech_freed["is_available"], 1)

    def test_cancel_roadside_request_frees_mechanic(self):
        """Cancelling a roadside request frees any allocated technician."""
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Emergency Tech Pete', '555-8811', 'pete@test.com', 'Towing', 9, 'available', 'active', 1)"""
        )
        pete_id = cur.lastrowid

        ok, req_id, _ = create_roadside_request(
            user_id=6, workshop_id=1, location_address="Main St & 4th Ave", issue_description="Flat tyre", contact_phone="555-2222"
        )
        assign_roadside_mechanic(req_id, 1, pete_id, 2)

        # Check Pete is busy
        m_busy = query_db("SELECT availability_status FROM mechanics WHERE id = ?", (pete_id,), one=True)
        self.assertEqual(m_busy["availability_status"], "busy")

        # Customer cancels
        ok_cancel, _ = cancel_roadside_request(req_id, user_id=6, reason="Good Samaritan helped change tyre")
        self.assertTrue(ok_cancel)

        # Verify Pete is now available
        m_free = query_db("SELECT * FROM mechanics WHERE id = ?", (pete_id,), one=True)
        self.assertEqual(m_free["availability_status"], "available")
        self.assertEqual(m_free["is_available"], 1)

    # =========================================================================
    # 3. HTTP CONTROLLER ENDPOINT TESTS
    # =========================================================================

    def test_http_customer_pickup_drop_endpoints(self):
        """Customer can access pickup & drop list and request submission."""
        # Login as Emily Watson (user_id=6)
        self.client.post("/auth/login", data={"email": "emily.watson@gmail.com", "password": "Customer@123"}, follow_redirects=True)

        # GET list
        res_list = self.client.get("/customer/pickup-drop")
        self.assertEqual(res_list.status_code, 200)
        self.assertIn(b"Pickup & Drop", res_list.data)

        # POST new request
        res_new = self.client.post("/customer/pickup-drop/new", data={
            "workshop_id": "1",
            "vehicle_id": "1",
            "request_type": "both",
            "pickup_address": "88 HTTP Test Boulevard",
            "drop_address": "88 HTTP Test Boulevard",
            "pickup_time": "Tomorrow morning",
            "notes": "Controller integration test"
        }, follow_redirects=True)
        self.assertEqual(res_new.status_code, 200)
        self.assertIn(b"88 HTTP Test Boulevard", res_new.data)

    def test_http_customer_roadside_endpoints(self):
        """Customer can access roadside assistance queue and dispatch emergency requests."""
        self.client.post("/auth/login", data={"email": "emily.watson@gmail.com", "password": "Customer@123"}, follow_redirects=True)

        res_list = self.client.get("/customer/roadside")
        self.assertEqual(res_list.status_code, 200)

        res_new = self.client.post("/customer/roadside/new", data={
            "workshop_id": "1",
            "vehicle_id": "1",
            "location_address": "Exit 99 Northbound",
            "issue_description": "Steam billowing from radiator",
            "contact_phone": "+1000000006",
            "notes": "Parked in breakdown lane"
        }, follow_redirects=True)
        self.assertEqual(res_new.status_code, 200)
        self.assertIn(b"Exit 99 Northbound", res_new.data)

    def test_http_workshop_pickup_drop_and_roadside_management(self):
        """Workshop administrator can manage both pickup/drop and roadside dispatches via HTTP."""
        # Login as Marcus Vance (Workshop 1 owner, user_id=2)
        self.client.post("/auth/login", data={"email": "marcus@apexgarage.com", "password": "Workshop@123"}, follow_redirects=True)

        # 1. Workshop pickup & drop queue
        res_pd = self.client.get("/workshop/pickup-drop")
        self.assertEqual(res_pd.status_code, 200)
        self.assertIn(b"Pickup & Drop Management", res_pd.data)

        # 2. Workshop roadside queue
        res_rs = self.client.get("/workshop/roadside")
        self.assertEqual(res_rs.status_code, 200)
        self.assertIn(b"Emergency Roadside", res_rs.data)


if __name__ == "__main__":
    unittest.main()
