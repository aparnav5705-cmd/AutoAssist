"""
Automated Test Suite for Phase 9: Tyres and Accessories Management
AutoAssist – Smart Vehicle Care Platform

Tests:
1. Workshop tyre management (add, edit, update stock, toggle status).
2. Workshop tyre input validation (brand, model, size, price, stock).
3. Workshop accessory management (add, edit, update stock, toggle status).
4. Workshop accessory input validation.
5. Customer tyre & accessory browsing, filtering, search, and availability views.
6. Order placement stock validation: rejecting unavailable or insufficient stock.
7. Order placement success: atomic stock deduction and accessory_order_items relationships.
8. Workshop orders view and fulfillment status progression.
9. Customer order cancellation with automatic inventory restocking.
10. Role-based access control and security isolation.
"""

import unittest
from pathlib import Path

from app import create_app
from database import init_db, query_db, execute_db
from seed import seed_database
from services.inventory_service import (
    get_tyres,
    get_tyre_by_id,
    add_tyre,
    update_tyre,
    update_tyre_stock,
    toggle_tyre_status,
    get_accessories,
    get_accessory_by_id,
    add_accessory,
    update_accessory,
    update_accessory_stock,
    toggle_accessory_status,
    place_order,
    get_user_orders,
    get_order_details,
    update_order_status,
    cancel_customer_order
)

class TestTyresAccessories(unittest.TestCase):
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
            seed_database(cls.app.config["DATABASE"])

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

    # ---------------------------------------------------------
    # 1. WORKSHOP TYRE MANAGEMENT
    # ---------------------------------------------------------

    def test_workshop_add_tyre_success(self):
        """Workshop administrator can register a new tyre in catalog."""
        ok, tyre_id, msg = add_tyre(
            brand="Goodyear",
            model="Eagle F1 Asymmetric 6",
            size="245/45 R19",
            tyre_type="Tubeless",
            season="Summer",
            vehicle_type="Car",
            price=189.50,
            stock_quantity=20,
            is_active=1
        )
        self.assertTrue(ok)
        self.assertIsNotNone(tyre_id)

        tyre = get_tyre_by_id(tyre_id)
        self.assertEqual(tyre["brand"], "Goodyear")
        self.assertEqual(tyre["model"], "Eagle F1 Asymmetric 6")
        self.assertEqual(tyre["size"], "245/45 R19")
        self.assertEqual(tyre["price"], 189.50)
        self.assertEqual(tyre["stock_quantity"], 20)
        self.assertEqual(tyre["is_active"], 1)

    def test_workshop_add_tyre_validation_errors(self):
        """Adding a tyre validates required fields, types, and non-negative numbers."""
        # Missing brand
        ok, _, err = add_tyre("", "Model", "205/55 R16", "Tubeless", "All-Season", "Car", 100, 5)
        self.assertFalse(ok)
        self.assertIn("brand", err.lower())

        # Invalid tyre type
        ok, _, err = add_tyre("Brand", "Model", "205/55 R16", "SolidRubber", "All-Season", "Car", 100, 5)
        self.assertFalse(ok)
        self.assertIn("invalid tyre type", err.lower())

        # Invalid vehicle type
        ok, _, err = add_tyre("Brand", "Model", "205/55 R16", "Tubeless", "All-Season", "Airplane", 100, 5)
        self.assertFalse(ok)
        self.assertIn("invalid vehicle type", err.lower())

        # Negative price
        ok, _, err = add_tyre("Brand", "Model", "205/55 R16", "Tubeless", "All-Season", "Car", -50.0, 5)
        self.assertFalse(ok)
        self.assertIn("greater than zero", err.lower())

        # Negative stock
        ok, _, err = add_tyre("Brand", "Model", "205/55 R16", "Tubeless", "All-Season", "Car", 100.0, -2)
        self.assertFalse(ok)
        self.assertIn("cannot be negative", err.lower())

    def test_workshop_edit_tyre_and_update_stock(self):
        """Workshop admin can edit tyre attributes and update stock levels."""
        # Create a dedicated tyre to edit
        ok_create, tid, _ = add_tyre("Dunlop", "Sport Maxx", "225/45 R17", "Tubeless", "Summer", "Car", 130.0, 15)
        self.assertTrue(ok_create)

        ok, msg = update_tyre(
            tyre_id=tid,
            brand="Dunlop",
            model="Sport Maxx RT2",
            size="225/45 R17",
            tyre_type="Tubeless",
            season="Summer",
            vehicle_type="Car",
            price=145.00,
            stock_quantity=25,
            is_active=1
        )
        self.assertTrue(ok)

        tyre = get_tyre_by_id(tid)
        self.assertEqual(tyre["model"], "Sport Maxx RT2")
        self.assertEqual(tyre["price"], 145.00)
        self.assertEqual(tyre["stock_quantity"], 25)

        # Update stock in 'set' mode
        ok_set, _ = update_tyre_stock(tid, 45, mode="set")
        self.assertTrue(ok_set)
        self.assertEqual(get_tyre_by_id(tid)["stock_quantity"], 45)

        # Update stock in 'adjust' mode (subtract 5)
        ok_adj, _ = update_tyre_stock(tid, -5, mode="adjust")
        self.assertTrue(ok_adj)
        self.assertEqual(get_tyre_by_id(tid)["stock_quantity"], 40)

        # Reject negative resulting stock
        ok_neg, _ = update_tyre_stock(tid, -50, mode="adjust")
        self.assertFalse(ok_neg)

    def test_workshop_toggle_tyre_status(self):
        """Toggling tyre status deactivates and reactivates it."""
        ok_create, tid, _ = add_tyre("Yokohama", "Advan Sport", "235/40 R18", "Tubeless", "Summer", "Car", 160.0, 10)
        self.assertTrue(ok_create)

        self.assertEqual(get_tyre_by_id(tid)["is_active"], 1)

        ok, msg = toggle_tyre_status(tid)
        self.assertTrue(ok)
        self.assertEqual(get_tyre_by_id(tid)["is_active"], 0)

        # Reactivate
        ok2, msg2 = toggle_tyre_status(tid)
        self.assertTrue(ok2)
        self.assertEqual(get_tyre_by_id(tid)["is_active"], 1)

    # ---------------------------------------------------------
    # 2. WORKSHOP ACCESSORY MANAGEMENT
    # ---------------------------------------------------------

    def test_workshop_add_accessory_success(self):
        """Workshop administrator can register a new accessory in catalog."""
        ok, acc_id, msg = add_accessory(
            name="Wireless Car Vacuum Cleaner",
            category="Maintenance Tools",
            description="8000Pa high power suction cordless car hoover with HEPA filter",
            compatible_vehicles="Universal",
            price=49.99,
            stock_quantity=50,
            is_active=1
        )
        self.assertTrue(ok)
        self.assertIsNotNone(acc_id)

        acc = get_accessory_by_id(acc_id)
        self.assertEqual(acc["name"], "Wireless Car Vacuum Cleaner")
        self.assertEqual(acc["category"], "Maintenance Tools")
        self.assertEqual(acc["price"], 49.99)
        self.assertEqual(acc["stock_quantity"], 50)
        self.assertEqual(acc["is_active"], 1)

    def test_workshop_add_accessory_validation_errors(self):
        """Adding an accessory validates required fields and positive pricing."""
        # Missing name
        ok, _, err = add_accessory("", "Electronics", "Desc", "Universal", 50, 10)
        self.assertFalse(ok)
        self.assertIn("name is required", err.lower())

        # Missing category
        ok, _, err = add_accessory("Dash Cam", "", "Desc", "Universal", 50, 10)
        self.assertFalse(ok)
        self.assertIn("category is required", err.lower())

        # Negative price
        ok, _, err = add_accessory("Dash Cam", "Electronics", "Desc", "Universal", -10, 10)
        self.assertFalse(ok)
        self.assertIn("greater than zero", err.lower())

    def test_workshop_edit_accessory_and_update_stock(self):
        """Workshop admin can edit accessory details and update stock."""
        ok_create, aid, _ = add_accessory("Portable Jump Starter", "Electronics", "1000A peak booster", "Universal", 89.99, 15)
        self.assertTrue(ok_create)

        ok, msg = update_accessory(
            accessory_id=aid,
            name="Portable Jump Starter Pro",
            category="Electronics",
            description="1500A peak heavy duty booster pack",
            compatible_vehicles="Universal",
            price=109.99,
            stock_quantity=30,
            is_active=1
        )
        self.assertTrue(ok)

        acc = get_accessory_by_id(aid)
        self.assertEqual(acc["name"], "Portable Jump Starter Pro")
        self.assertEqual(acc["price"], 109.99)
        self.assertEqual(acc["stock_quantity"], 30)

        # Update stock in 'set' mode
        ok_set, _ = update_accessory_stock(aid, 50, mode="set")
        self.assertTrue(ok_set)
        self.assertEqual(get_accessory_by_id(aid)["stock_quantity"], 50)

        # Update stock in 'adjust' mode
        ok_adj, _ = update_accessory_stock(aid, -10, mode="adjust")
        self.assertTrue(ok_adj)
        self.assertEqual(get_accessory_by_id(aid)["stock_quantity"], 40)

    def test_workshop_toggle_accessory_status(self):
        """Toggling accessory status deactivates and reactivates it."""
        ok_create, aid, _ = add_accessory("Cup Holder Expander", "Interior Protection", "Holds bottles up to 40oz", "Universal", 19.99, 20)
        self.assertTrue(ok_create)

        self.assertEqual(get_accessory_by_id(aid)["is_active"], 1)

        ok, _ = toggle_accessory_status(aid)
        self.assertTrue(ok)
        self.assertEqual(get_accessory_by_id(aid)["is_active"], 0)

        # Reactivate
        ok2, _ = toggle_accessory_status(aid)
        self.assertTrue(ok2)
        self.assertEqual(get_accessory_by_id(aid)["is_active"], 1)

    # ---------------------------------------------------------
    # 3. CUSTOMER BROWSING & FILTERS
    # ---------------------------------------------------------

    def test_customer_browse_tyres_with_filters(self):
        """Customer can filter tyres by vehicle type, season, and in-stock status."""
        all_tyres = get_tyres(active_only=True)
        self.assertGreaterEqual(len(all_tyres), 4)

        # Filter by vehicle type 'SUV'
        suv_tyres = get_tyres(vehicle_type="SUV", active_only=True)
        self.assertTrue(all(t["vehicle_type"] == "SUV" for t in suv_tyres))

        # Filter by season 'Summer'
        summer_tyres = get_tyres(season="Summer", active_only=True)
        self.assertTrue(all(t["season"] == "Summer" for t in summer_tyres))

    def test_customer_browse_accessories_with_filters(self):
        """Customer can filter accessories by category and search term."""
        all_acc = get_accessories(active_only=True)
        self.assertGreaterEqual(len(all_acc), 4)

        # Category filter
        electronics = get_accessories(category="Electronics", active_only=True)
        self.assertTrue(all(a["category"] == "Electronics" for a in electronics))

        # Search query
        search_res = get_accessories(search_query="Inflator", active_only=True)
        self.assertGreaterEqual(len(search_res), 1)
        self.assertIn("Inflator", search_res[0]["name"])

    # ---------------------------------------------------------
    # 4. ORDER PLACEMENT & STRICT STOCK ENFORCEMENT
    # ---------------------------------------------------------

    def test_order_placement_insufficient_stock_rejected(self):
        """CRITICAL: Do not allow ordering unavailable or insufficient stock."""
        # Create an item with exact known stock
        ok_create, tid, _ = add_tyre("Pirelli", "Cinturato P7", "215/55 R17", "Tubeless", "All-Season", "Car", 150.0, stock_quantity=8)
        self.assertTrue(ok_create)

        # Attempt to order 12 units when only 8 are available
        items = [{"type": "tyre", "id": tid, "quantity": 12}]

        ok, order_id, order_num, err = place_order(
            user_id=6,
            items=items,
            shipping_address="101 Pine St, Springfield, OR"
        )

        self.assertFalse(ok)
        self.assertIsNone(order_id)
        self.assertIn("insufficient stock", err.lower())

        # Verify stock was untouched
        tyre_after = get_tyre_by_id(tid)
        self.assertEqual(tyre_after["stock_quantity"], 8)

    def test_order_placement_zero_stock_rejected(self):
        """Ordering an item with zero stock is strictly rejected."""
        ok_create, aid, _ = add_accessory("Emergency Flare Pack", "Safety", "Roadside kit", "Universal", 25.0, stock_quantity=0)
        self.assertTrue(ok_create)

        items = [{"type": "accessory", "id": aid, "quantity": 1}]
        ok, order_id, _, err = place_order(
            user_id=6,
            items=items,
            shipping_address="101 Pine St, Springfield, OR"
        )

        self.assertFalse(ok)
        self.assertIsNone(order_id)
        self.assertIn("insufficient stock", err.lower())

    def test_order_placement_success_and_stock_deduction(self):
        """Confirmed order atomically creates order items and reduces warehouse stock."""
        ok_t, tid, _ = add_tyre("Michelin", "CrossClimate 2", "205/60 R16", "Tubeless", "All-Season", "Car", 140.0, stock_quantity=20)
        ok_a, aid, _ = add_accessory("Solar Tire Pressure Monitor", "Electronics", "Wireless 4-sensor TPMS", "Universal", 60.0, stock_quantity=15)
        self.assertTrue(ok_t and ok_a)

        items = [
            {"type": "tyre", "id": tid, "quantity": 4},
            {"type": "accessory", "id": aid, "quantity": 2}
        ]

        ok, order_id, order_num, msg = place_order(
            user_id=6,
            items=items,
            shipping_address="742 Evergreen Terrace, Springfield, OR 97477",
            payment_status="paid"
        )

        self.assertTrue(ok)
        self.assertIsNotNone(order_id)
        self.assertTrue(order_num.startswith("ORD-"))

        # Verify stock was deducted accurately: 20 - 4 = 16; 15 - 2 = 13
        tyre_updated = get_tyre_by_id(tid)
        acc_updated = get_accessory_by_id(aid)
        self.assertEqual(tyre_updated["stock_quantity"], 16)
        self.assertEqual(acc_updated["stock_quantity"], 13)

        # Verify order records and relationships
        order = get_order_details(order_id, user_id=6)
        self.assertEqual(order["order_number"], order_num)
        self.assertEqual(order["order_status"], "placed")
        self.assertEqual(order["payment_status"], "paid")
        self.assertEqual(len(order["items"]), 2)

        # Expected total: (4 * 140.00) + (2 * 60.00) = 560.00 + 120.00 = 680.00
        self.assertAlmostEqual(order["total_amount"], 680.00, places=2)

    # ---------------------------------------------------------
    # 5. ORDER FULFILLMENT & CANCELLATION RESTOCKING
    # ---------------------------------------------------------

    def test_workshop_update_order_status_lifecycle(self):
        """Workshop admin can advance order status: placed -> processing -> shipped -> delivered."""
        ok_a, aid, _ = add_accessory("Car Trash Can", "Interior Protection", "Leakproof bin", "Universal", 15.0, stock_quantity=10)
        items = [{"type": "accessory", "id": aid, "quantity": 1}]
        ok, order_id, _, _ = place_order(6, items, "Sample Address")
        self.assertTrue(ok)

        # Update to processing
        ok_proc, _ = update_order_status(order_id, "processing")
        self.assertTrue(ok_proc)
        self.assertEqual(get_order_details(order_id)["order_status"], "processing")

        # Update to shipped
        ok_ship, _ = update_order_status(order_id, "shipped")
        self.assertTrue(ok_ship)
        self.assertEqual(get_order_details(order_id)["order_status"], "shipped")

        # Update to delivered
        ok_del, _ = update_order_status(order_id, "delivered")
        self.assertTrue(ok_del)
        self.assertEqual(get_order_details(order_id)["order_status"], "delivered")

    def test_customer_order_cancellation_and_automatic_restock(self):
        """Cancelling an order automatically restocks the items into warehouse inventory."""
        ok_a, aid, _ = add_accessory("Bluetooth FM Transmitter", "Electronics", "Dual USB charger", "Universal", 20.0, stock_quantity=25)
        initial_stock = 25

        # Place order for 5 units
        items = [{"type": "accessory", "id": aid, "quantity": 5}]
        ok, order_id, _, _ = place_order(6, items, "101 Pine St")
        self.assertTrue(ok)

        # Stock should have decreased by 5 -> 20
        self.assertEqual(get_accessory_by_id(aid)["stock_quantity"], 20)

        # Customer cancels newly placed order
        ok_cancel, msg = cancel_customer_order(order_id, user_id=6, reason="Customer cancelled")
        self.assertTrue(ok_cancel)

        # Order status should now be cancelled
        self.assertEqual(get_order_details(order_id)["order_status"], "cancelled")

        # Stock must be RESTOCKED back to 25
        self.assertEqual(get_accessory_by_id(aid)["stock_quantity"], initial_stock)

    def test_cannot_cancel_shipped_order(self):
        """Customer cannot cancel an order once it is shipped or delivered."""
        ok_a, aid, _ = add_accessory("Microfiber Towels 6-Pack", "Maintenance Tools", "Detailing towels", "Universal", 18.0, stock_quantity=10)
        items = [{"type": "accessory", "id": aid, "quantity": 1}]
        ok, order_id, _, _ = place_order(6, items, "101 Pine St")
        self.assertTrue(ok)

        update_order_status(order_id, "shipped")

        # Customer attempts cancellation
        ok_cancel, err = cancel_customer_order(order_id, user_id=6)
        self.assertFalse(ok_cancel)
        self.assertIn("cannot cancel", err.lower())

    # ---------------------------------------------------------
    # 6. HTTP ROUTE & AUTHORIZATION TESTS
    # ---------------------------------------------------------

    def test_workshop_tyres_http_routes(self):
        """Test workshop tyres and accessories web endpoints."""
        # Login as workshop admin
        self.client.post("/auth/login", data={"email": "marcus@apexgarage.com", "password": "Workshop@123"}, follow_redirects=True)

        # GET /workshop/tyres
        resp = self.client.get("/workshop/tyres")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Tyres Inventory Management", resp.data)

        # GET /workshop/accessories
        resp_acc = self.client.get("/workshop/accessories")
        self.assertEqual(resp_acc.status_code, 200)
        self.assertIn(b"Accessories Inventory Management", resp_acc.data)

        # GET /workshop/orders
        resp_ord = self.client.get("/workshop/orders")
        self.assertEqual(resp_ord.status_code, 200)
        self.assertIn(b"Customer Orders", resp_ord.data)

    def test_customer_tyres_and_accessories_http_routes(self):
        """Test customer catalog and ordering web endpoints."""
        # Login as customer
        self.client.post("/auth/login", data={"email": "emily.watson@gmail.com", "password": "Customer@123"}, follow_redirects=True)

        # GET /customer/tyres
        resp_tyres = self.client.get("/customer/tyres")
        self.assertEqual(resp_tyres.status_code, 200)
        self.assertIn(b"Certified Vehicle Tyres", resp_tyres.data)

        # GET /customer/accessories
        resp_acc = self.client.get("/customer/accessories")
        self.assertEqual(resp_acc.status_code, 200)
        self.assertIn(b"Car Accessories", resp_acc.data)

        # GET /customer/orders
        resp_ord = self.client.get("/customer/orders")
        self.assertEqual(resp_ord.status_code, 200)
        self.assertIn(b"My Orders", resp_ord.data)

        # POST /customer/orders/create
        order_resp = self.client.post(
            "/customer/orders/create",
            data={
                "item_type": "accessory",
                "item_id": 1,
                "quantity": 1,
                "shipping_address": "456 Elm St, Springfield, OR 97477",
                "payment_status": "paid"
            },
            follow_redirects=True
        )
        self.assertEqual(order_resp.status_code, 200)
        self.assertIn(b"Order", order_resp.data)

    def test_customer_forbidden_from_workshop_tyre_routes(self):
        """Customer role receives 403 Forbidden when attempting to access workshop routes."""
        self.client.post("/auth/login", data={"email": "emily.watson@gmail.com", "password": "Customer@123"}, follow_redirects=True)
        resp = self.client.get("/workshop/tyres")
        self.assertEqual(resp.status_code, 403)

if __name__ == "__main__":
    unittest.main()
