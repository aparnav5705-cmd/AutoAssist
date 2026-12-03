"""
Verification Suite for Older Passenger Cars & Two-Wheelers Update in AutoAssist.
Tests:
1. Vehicle catalog completeness (all older car brands/models and motorcycles/scooters).
2. Removal of Tesla and futuristic vehicle options from seeded data and UI.
3. Car and Two-Wheeler service options catalog and route filtering.
4. Customer adding older Car & Two-Wheeler via HTTP and completing full booking flow for both.
5. Inline vehicle creation during service booking flow.
"""

import unittest
from datetime import date, timedelta
from pathlib import Path

from app import create_app
from database import init_db, query_db
from seed import seed_database
from utils.vehicle_catalog import (
    VEHICLE_CATALOG,
    SERVICE_OPTIONS_BY_CATEGORY,
    normalize_vehicle_type,
)


class TestOlderCarsAndTwoWheelers(unittest.TestCase):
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
            seed_database(self.app.config["DATABASE"], force=True)

    def login_customer(self):
        return self.client.post(
            "/login",
            data={"email": "emily.watson@gmail.com", "password": "Customer@123"},
        )

    def test_catalog_contains_all_required_cars_and_two_wheelers(self):
        cars = VEHICLE_CATALOG["Car"]
        car_models = {b: [m["model"] for m in lst] for b, lst in cars.items()}
        for expected in ["Maruti 800", "Alto", "Wagon R", "Swift (Older Generations)", "Zen", "Omni", "Esteem"]:
            self.assertIn(expected, car_models["Maruti Suzuki"])
        for expected in ["Santro", "Getz", "i10", "i20 (Older Generations)", "Accent"]:
            self.assertIn(expected, car_models["Hyundai"])
        for expected in ["Indica", "Nano", "Indigo"]:
            self.assertIn(expected, car_models["Tata"])
        for expected in ["Qualis", "Innova (Older Models)"]:
            self.assertIn(expected, car_models["Toyota"])
        for expected in ["Bolero", "Scorpio (Older Models)"]:
            self.assertIn(expected, car_models["Mahindra"])
        self.assertIn("City (Older Generations)", car_models["Honda"])

        tw = VEHICLE_CATALOG["Two-Wheeler"]
        tw_models = {b: [m["model"] for m in lst] for b, lst in tw.items()}
        self.assertIn("Splendor", tw_models["Hero"])
        self.assertIn("Passion", tw_models["Hero"])
        self.assertIn("Pleasure", tw_models["Hero"])
        self.assertIn("Shine", tw_models["Honda"])
        self.assertIn("Unicorn", tw_models["Honda"])
        self.assertIn("Activa", tw_models["Honda"])
        self.assertIn("Pulsar", tw_models["Bajaj"])
        self.assertIn("Discover", tw_models["Bajaj"])
        self.assertIn("Apache", tw_models["TVS"])
        self.assertIn("Jupiter", tw_models["TVS"])
        self.assertIn("Scooty Pep+", tw_models["TVS"])
        self.assertIn("Classic 350", tw_models["Royal Enfield"])
        self.assertIn("FZ", tw_models["Yamaha"])
        self.assertIn("Access", tw_models["Suzuki"])

    def test_service_options_completeness(self):
        car_svc_names = [s["name"] for s in SERVICE_OPTIONS_BY_CATEGORY["Car"]]
        self.assertEqual(
            car_svc_names,
            [
                "General Service",
                "Engine Repair",
                "Oil Change",
                "Brake Repair",
                "Battery Replacement",
                "AC Repair",
                "Tyre Replacement",
                "Denting and Painting",
                "Clutch and Gearbox Repair",
            ],
        )

        tw_svc_names = [s["name"] for s in SERVICE_OPTIONS_BY_CATEGORY["Two-Wheeler"]]
        self.assertEqual(
            tw_svc_names,
            [
                "General Service",
                "Engine Repair",
                "Oil Change",
                "Brake Repair",
                "Chain Adjustment and Lubrication",
                "Battery Replacement",
                "Tyre Replacement",
                "Puncture Repair",
                "Clutch and Gear Repair",
            ],
        )

    def test_no_tesla_in_seed_or_pages(self):
        with self.app.app_context():
            tesla = query_db("SELECT id FROM vehicles WHERE brand LIKE '%Tesla%' OR model LIKE '%Model 3%'")
            self.assertEqual(len(tesla), 0)

        res_home = self.client.get("/")
        self.assertEqual(res_home.status_code, 200)
        html = res_home.data.decode("utf-8")
        self.assertNotIn("Tesla", html)
        self.assertIn("Cars", html)
        self.assertIn("Two-Wheelers", html)
        self.assertIn("Maruti 800", html)
        self.assertIn("Honda Activa", html)

    def test_service_filtering_cars_vs_two_wheelers(self):
        res_car = self.client.get("/services?vehicle_type=Car")
        self.assertEqual(res_car.status_code, 200)
        self.assertIn(b"Denting and Painting", res_car.data)
        self.assertNotIn(b"Chain Adjustment and Lubrication", res_car.data)

        res_tw = self.client.get("/services?vehicle_type=Two-Wheeler")
        self.assertEqual(res_tw.status_code, 200)
        self.assertIn(b"Chain Adjustment and Lubrication", res_tw.data)
        self.assertIn(b"Puncture Repair", res_tw.data)
        self.assertNotIn(b"AC Repair", res_tw.data)

    def test_customer_can_add_older_car_and_two_wheeler_and_book_both(self):
        self.login_customer()
        future_date = (date.today() + timedelta(days=3)).isoformat()

        # 1. Add older Car (Maruti 800) via POST
        res_car = self.client.post(
            "/customer/vehicles/add",
            data={
                "vehicle_type": "Car",
                "brand": "Maruti Suzuki",
                "model": "Maruti 800",
                "year": "2004",
                "fuel_type": "Petrol",
                "color": "White",
                "odometer": "92000",
                "registration_number": "KL-08-M800-1",
            },
            follow_redirects=True,
        )
        self.assertEqual(res_car.status_code, 200)
        self.assertIn(b"Maruti 800", res_car.data)

        with self.app.app_context():
            tw_srv = query_db(
                "SELECT id FROM services WHERE workshop_id = 1 AND vehicle_type = 'Two-Wheeler' AND name = 'Chain Adjustment and Lubrication'",
                one=True,
            )
            self.assertIsNotNone(tw_srv)
            tw_srv_id = str(tw_srv["id"])

        # 2. Add Two-Wheeler (Hero Splendor) inline during booking flow
        res_book_tw = self.client.post(
            "/customer/bookings/new",
            data={
                "vehicle_mode": "new",
                "vehicle_type": "Two-Wheeler",
                "brand": "Hero",
                "model": "Splendor",
                "year": "2014",
                "fuel_type": "Petrol",
                "registration_number": "KL-08-SP-2014",
                "workshop_id": "1",
                "service_id": tw_srv_id,
                "booking_date": future_date,
                "preferred_time_slot": "10:00 AM",
                "notes": "Chain loose and making rattling sound",
            },
            follow_redirects=True,
        )
        self.assertEqual(res_book_tw.status_code, 200)
        self.assertIn(b"Booking request submitted successfully", res_book_tw.data)

        with self.app.app_context():
            v_tw = query_db("SELECT * FROM vehicles WHERE registration_number = 'KL-08-SP-2014'", one=True)
            self.assertIsNotNone(v_tw)
            self.assertEqual(v_tw["vehicle_type"], "Two-Wheeler")
            self.assertEqual(v_tw["brand"], "Hero")
            self.assertEqual(v_tw["model"], "Splendor")

            v_car = query_db("SELECT * FROM vehicles WHERE registration_number = 'KL-08-M800-1'", one=True)
            self.assertIsNotNone(v_car)
            self.assertEqual(v_car["vehicle_type"], "Car")

        # 3. Also book a Car service for the newly added Maruti 800
        res_book_car = self.client.post(
            "/customer/bookings/new",
            data={
                "vehicle_mode": "existing",
                "vehicle_id": str(v_car["id"]),
                "workshop_id": "1",
                "service_id": "2",  # General Service for Car at Workshop 1
                "booking_date": future_date,
                "preferred_time_slot": "12:00 PM",
                "notes": "Periodic tune-up for older Maruti 800",
            },
            follow_redirects=True,
        )
        self.assertEqual(res_book_car.status_code, 200)
        self.assertIn(b"Booking request submitted successfully", res_book_car.data)

    def test_normalize_vehicle_type_helper(self):
        self.assertEqual(normalize_vehicle_type("", "Hero", "Splendor"), "Two-Wheeler")
        self.assertEqual(normalize_vehicle_type("", "Honda", "Activa"), "Two-Wheeler")
        self.assertEqual(normalize_vehicle_type("", "Honda", "City (Older Generations)"), "Car")
        self.assertEqual(normalize_vehicle_type("Two-Wheeler", "Honda", "Shine"), "Two-Wheeler")
