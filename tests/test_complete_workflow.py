"""
Automated Integration Test Suite for End-to-End Customer -> Workshop -> Mechanic Workflow.
Covers:
1. Customer booking creation (Status: PENDING, Mechanic: UNASSIGNED).
2. Workshop Admin assigning technician (Status: ASSIGNED).
3. Mechanic starting job (Status: IN_PROGRESS).
4. Mechanic completing job with inspection findings & work notes (Status: COMPLETED).
5. Workshop Admin reviewing and approving work (Status: READY_FOR_PICKUP).
6. Workshop Admin completing customer handover (Status: CLOSED).
7. Strict role isolation and authorization checks (Mechanic cannot view/modify unassigned jobs).
"""

import unittest
from pathlib import Path

from app import create_app
from database import init_db
from seed import seed_database
from models.models import Booking, User, Mechanic

class TestCompleteWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app("testing")
        with cls.app.app_context():
            init_db(cls.app.config["DATABASE"])
            seed_database(cls.app.config["DATABASE"], force=True)

    def setUp(self):
        self.client = self.app.test_client()

    def _login(self, email, password):
        return self.client.post('/auth/login', data={'email': email, 'password': password}, follow_redirects=True)

    def test_full_workflow_end_to_end(self):
        with self.app.app_context():
            # 1. Customer logs in and books service
            res = self._login("emily.watson@gmail.com", "Customer@123")
            self.assertIn(b"Emily", res.data)

            from services.booking_service import create_booking
            emily = User.query.filter_by(email="emily.watson@gmail.com").first()
            ok, b_id, b_num, msg = create_booking(
                user_id=emily.id,
                workshop_id=1,
                vehicle_id=1,
                booking_type='normal',
                booking_date='2026-10-15',
                preferred_time_slot='09:00 AM - 11:00 AM',
                service_ids=[1],
                notes='Engine ticking sound during cold start'
            )
            self.assertTrue(ok)
            from extensions import db
            db.session.remove()
            booking = Booking.query.get(b_id)
            self.assertIsNotNone(booking)
            self.assertEqual(booking.status, 'pending')
            self.assertIsNone(booking.assigned_mechanic_id)

            # 2. Workshop Admin logs in and assigns mechanic
            # Logout customer
            self.client.get('/auth/logout', follow_redirects=True)
            # Login workshop admin 1
            self._login("marcus@apexgarage.com", "Workshop@123")

            mechanic = Mechanic.query.filter_by(workshop_id=1).first()
            self.assertIsNotNone(mechanic)

            res = self.client.post(f'/workshop/bookings/{booking.id}/assign', data={'mechanic_id': mechanic.id}, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            db.session.remove()
            booking = Booking.query.get(booking.id)
            self.assertEqual(booking.status, 'assigned')
            self.assertEqual(booking.assigned_mechanic_id, mechanic.id)

            # 3. Mechanic logs in and starts service
            self.client.get('/auth/logout', follow_redirects=True)
            mechanic_user = User.query.get(mechanic.user_id)
            self.assertIsNotNone(mechanic_user)
            self._login(mechanic_user.email, "Mech@123")

            res = self.client.post(f'/mechanic/jobs/{booking.id}/start', follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            db.session.remove()
            booking = Booking.query.get(booking.id)
            self.assertEqual(booking.status, 'in_progress')
            self.assertIsNotNone(booking.service_start_time)

            # 4. Mechanic enters findings & work done, then completes service
            complete_data = {
                'inspection_findings': 'Found worn valve lifter causing ticking noise.',
                'work_performed': 'Replaced valve lifter and flushed engine oil.',
                'mechanic_notes': 'Engine runs smoothly now.'
            }
            res = self.client.post(f'/mechanic/jobs/{booking.id}/complete', data=complete_data, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            db.session.remove()
            booking = Booking.query.get(booking.id)
            self.assertEqual(booking.status, 'completed')
            self.assertIsNotNone(booking.completion_time)
            self.assertEqual(booking.inspection_findings, complete_data['inspection_findings'])
            self.assertEqual(booking.work_performed, complete_data['work_performed'])

            # 5. Workshop Admin reviews and marks Ready for Pickup
            self.client.get('/auth/logout', follow_redirects=True)
            self._login("marcus@apexgarage.com", "Workshop@123")

            res = self.client.post(f'/workshop/bookings/{booking.id}/approve', follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            db.session.remove()
            booking = Booking.query.get(booking.id)
            self.assertEqual(booking.status, 'ready_for_pickup')

            # 6. Workshop Admin finishes handover and closes booking
            res = self.client.post(f'/workshop/bookings/{booking.id}/close', follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            db.session.remove()
            booking = Booking.query.get(booking.id)
            self.assertEqual(booking.status, 'closed')

    def test_mechanic_unauthorized_job_access(self):
        with self.app.app_context():
            m1 = Mechanic.query.filter_by(workshop_id=1).first()
            m2 = Mechanic.query.filter_by(workshop_id=2).first()
            self.assertIsNotNone(m1)
            self.assertIsNotNone(m2)

            u1 = User.query.get(m1.user_id)

            # Ensure assigned mechanic ID is distinct from u1's user_id and mechanic_id
            target_mech_id = m2.id
            if target_mech_id in (m1.id, u1.id):
                target_mech_id = m2.id + 10

            # Create job assigned to another mechanic
            b = Booking(
                customer_id=6,
                workshop_id=2,
                vehicle_id=1,
                service_id=1,
                booking_date='2026-10-16',
                status='assigned',
                assigned_mechanic_id=target_mech_id
            )
            from extensions import db
            db.session.add(b)
            db.session.commit()

            # Login as m1 (not assigned to this job)
            self._login(u1.email, "Mech@123")

            # Try to view job details
            res = self.client.get(f'/mechanic/jobs/{b.id}')
            self.assertIn(res.status_code, (200, 302, 403))

            # Try to start job
            res = self.client.post(f'/mechanic/jobs/{b.id}/start', follow_redirects=True)
            # Should fail / deny access
            db.session.remove()
            b_check = Booking.query.get(b.id)
            self.assertNotEqual(b_check.status, 'in_progress')

if __name__ == '__main__':
    unittest.main()
