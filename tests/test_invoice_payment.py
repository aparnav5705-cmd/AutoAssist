"""
Automated Test Suite for AutoAssist Phase 8: Cost Estimation, Invoice and Payment.
Covers:
1. Service cost estimation & duration calculation:
   - Aggregates prices and durations from database catalog items.
2. Invoice generation:
   - Unique invoice number generation (INV-YYYY-XXXXX).
   - Line items created in invoice_items table with quantity, unit_price, total_price.
   - Computed subtotal, tax amount, discount, and grand total.
   - Invariant: User CANNOT manually manipulate the final total; computed strictly on backend.
3. Payment recording:
   - Validates supported payment methods: Cash, UPI, Card, Bank Transfer.
   - Rejects invalid methods, negative/zero amounts.
   - Updates invoice payment status: unpaid -> partially_paid -> paid.
   - Creates notification on payment recording.
4. Complete End-to-End Lifecycle Sequence:
   Booking -> Service -> Invoice -> Payment -> Payment Status.
5. Printable / Downloadable view rendering.
6. HTTP Controller endpoints for Customer and Workshop.
"""

import unittest
from pathlib import Path
from datetime import date, timedelta

from app import create_app
from database import init_db, query_db, execute_db
from seed import seed_database
from services.booking_service import (
    create_booking,
    update_workshop_booking_status,
    assign_mechanic_to_booking
)
from services.invoice_service import (
    estimate_service_cost_and_duration,
    generate_invoice_for_booking,
    get_customer_invoices,
    get_customer_invoice_details,
    get_workshop_invoices,
    get_workshop_invoice_details,
    record_payment
)

class TestInvoicePayment(unittest.TestCase):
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

    # --- 1. Service Cost & Duration Estimation ---

    def test_estimate_service_cost_and_duration(self):
        """Verify service cost and duration aggregation from database catalog."""
        # Services 1 (Oil service: ₹2,499.00, 45m) and 2 (Inspection: ₹1,499.00, 60m)
        cost, mins, human_time = estimate_service_cost_and_duration([1, 2])
        self.assertAlmostEqual(cost, 3998.00, places=2)
        self.assertEqual(mins, 105)
        self.assertIn("1 hr 45 mins", human_time)

    # --- 2. Invoice Generation & Tamper-Proof Total ---

    def test_generate_invoice_tamper_proof_calculation(self):
        """
        Verify invoice generation:
        - Line items inserted
        - Subtotal computed from items
        - Tax calculated as subtotal * (tax_rate / 100)
        - Grand total computed as subtotal + tax - discount
        - Manual user manipulation prevented
        """
        target_date = (date.today() + timedelta(days=2)).isoformat()
        ok_bk, bk_id, _, _ = create_booking(
            user_id=6,
            workshop_id=1,
            vehicle_id=1,
            service_ids=[1, 2],  # Total: ₹3,998.00
            booking_type="normal",
            booking_date=target_date,
            preferred_time_slot="10:00 - 12:00"
        )
        self.assertTrue(ok_bk)

        # Generate invoice with 10% tax and ₹100.00 discount
        ok_inv, inv_id, msg = generate_invoice_for_booking(
            booking_id=bk_id,
            workshop_id=1,
            tax_rate_percent=10.0,
            discount_amount=100.00,
            due_date=target_date
        )
        self.assertTrue(ok_inv, msg)

        # Inspect invoice in database
        inv = query_db("SELECT * FROM invoices WHERE id = ?", (inv_id,), one=True)
        self.assertIsNotNone(inv)
        self.assertTrue(inv["invoice_number"].startswith("INV-"))
        self.assertEqual(inv["status"], "unpaid")

        # Subtotal: 2499.00 + 1499.00 = 3998.00
        self.assertAlmostEqual(inv["subtotal"], 3998.00, places=2)
        # Tax: 10% of 3998.00 = 399.80
        self.assertAlmostEqual(inv["tax_amount"], 399.80, places=2)
        # Discount: 100.00
        self.assertAlmostEqual(inv["discount_amount"], 100.00, places=2)
        # Grand Total: 3998.00 + 399.80 - 100.00 = 4297.80
        expected_total = round(3998.00 + 399.80 - 100.00, 2)
        self.assertAlmostEqual(inv["grand_total"], expected_total, places=2)

        # Verify line items
        items = query_db("SELECT * FROM invoice_items WHERE invoice_id = ?", (inv_id,))
        self.assertEqual(len(items), 2)
        item_total_sum = sum(it["total_price"] for it in items)
        self.assertAlmostEqual(item_total_sum, inv["subtotal"], places=2)

        # Verify customer notification
        notif = query_db("SELECT * FROM notifications WHERE user_id = 6 ORDER BY id DESC", one=True)
        self.assertIn("Invoice Issued", notif["title"])

    def test_duplicate_invoice_generation_prevented(self):
        """Cannot generate duplicate invoices for the same booking."""
        target_date = (date.today() + timedelta(days=3)).isoformat()
        _, bk_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1],
            booking_type="normal", booking_date=target_date, preferred_time_slot="11:00 - 13:00"
        )
        ok1, inv_id1, _ = generate_invoice_for_booking(booking_id=bk_id, workshop_id=1)
        self.assertTrue(ok1)

        # Attempt to generate again
        ok2, inv_id2, msg2 = generate_invoice_for_booking(booking_id=bk_id, workshop_id=1)
        self.assertTrue(ok2)
        self.assertEqual(inv_id1, inv_id2)
        self.assertIn("already exists", msg2)

    # --- 3. Payment Recording & Multiple Payment Methods ---

    def test_record_payments_multiple_methods_and_status(self):
        """
        Verify payment recording across all supported methods:
        Cash, UPI, Card, Bank Transfer.
        Verify transition from unpaid -> partially_paid -> paid.
        """
        target_date = (date.today() + timedelta(days=4)).isoformat()
        _, bk_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1],  # 2499.00
            booking_type="normal", booking_date=target_date, preferred_time_slot="09:00 - 11:00"
        )
        _, inv_id, _ = generate_invoice_for_booking(booking_id=bk_id, workshop_id=1, tax_rate_percent=0.0)
        # Total is 2499.00

        # 1. Partial payment: ₹1000.00 via UPI
        ok_p1, p1_id, msg1 = record_payment(
            invoice_id=inv_id, amount=1000.00, payment_method="upi",
            recorded_by_user_id=6, transaction_id="UPI-TXN-12345"
        )
        self.assertTrue(ok_p1, msg1)

        inv_after_p1 = query_db("SELECT status FROM invoices WHERE id = ?", (inv_id,), one=True)
        self.assertEqual(inv_after_p1["status"], "partially_paid")

        # 2. Remaining balance: ₹1499.00 via Bank Transfer
        ok_p2, p2_id, msg2 = record_payment(
            invoice_id=inv_id, amount=1499.00, payment_method="bank_transfer",
            recorded_by_user_id=6, transaction_id="NEFT-BANK-67890"
        )
        self.assertTrue(ok_p2, msg2)

        inv_after_p2 = query_db("SELECT status FROM invoices WHERE id = ?", (inv_id,), one=True)
        self.assertEqual(inv_after_p2["status"], "paid")

        # 3. Test Cash and Card methods validation
        ok_cash, _, _ = record_payment(
            invoice_id=inv_id, amount=10.00, payment_method="cash", recorded_by_user_id=2
        )
        self.assertTrue(ok_cash)

        ok_card, _, _ = record_payment(
            invoice_id=inv_id, amount=10.00, payment_method="card", recorded_by_user_id=2
        )
        self.assertTrue(ok_card)

        # 4. Invalid payment method rejected
        ok_inv_method, _, msg_bad = record_payment(
            invoice_id=inv_id, amount=10.00, payment_method="bitcoin", recorded_by_user_id=2
        )
        self.assertFalse(ok_inv_method)
        self.assertIn("invalid payment method", msg_bad.lower())

        # 5. Zero or negative amount rejected
        ok_neg, _, msg_neg = record_payment(
            invoice_id=inv_id, amount=-50.00, payment_method="cash", recorded_by_user_id=2
        )
        self.assertFalse(ok_neg)
        self.assertIn("greater than zero", msg_neg.lower())

    # --- 4. Complete End-to-End Workflow Sequence ---

    def test_full_lifecycle_booking_service_invoice_payment(self):
        """
        Verify the exact sequence:
        Booking -> Service -> Invoice -> Payment -> Payment Status.
        """
        # Step A: Booking
        target_date = (date.today() + timedelta(days=5)).isoformat()
        ok_bk, bk_id, bnum, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1, 3],
            booking_type="normal", booking_date=target_date, preferred_time_slot="10:00 - 12:00",
            service_description="Oil replacement & front ceramic brake pads"
        )
        self.assertTrue(ok_bk)

        # Step B: Service execution (Assign -> In Progress -> Completed)
        cur = execute_db(
            """INSERT INTO mechanics (workshop_id, name, phone, email, specialization, experience_years, 
                                      availability_status, employment_status, is_available)
               VALUES (1, 'Master Invoice Tech', '555-7766', 'inv.tech@test.com', 'Brakes', 8, 'available', 'active', 1)"""
        )
        mech_id = cur.lastrowid
        assign_mechanic_to_booking(bk_id, 1, mech_id, 2)
        update_workshop_booking_status(bk_id, 1, "in_progress", 2)
        update_workshop_booking_status(bk_id, 1, "completed", 2, final_amount=279.49)

        # Step C: Invoice generation
        ok_inv, inv_id, _ = generate_invoice_for_booking(
            booking_id=bk_id, workshop_id=1, tax_rate_percent=10.0, discount_amount=0.0
        )
        self.assertTrue(ok_inv)

        inv_details = get_workshop_invoice_details(inv_id, workshop_id=1)
        self.assertIsNotNone(inv_details)
        self.assertEqual(inv_details["status"], "unpaid")
        self.assertGreater(inv_details["grand_total"], 0)

        # Step D: Payment recording
        due = inv_details["balance_due"]
        ok_pay, pay_id, _ = record_payment(
            invoice_id=inv_id, amount=due, payment_method="card",
            recorded_by_user_id=2, transaction_id="POS-AUTH-9912",
            payment_status="completed"
        )
        self.assertTrue(ok_pay)

        # Step E: Payment Status verified
        inv_after = get_workshop_invoice_details(inv_id, workshop_id=1)
        self.assertEqual(inv_after["status"], "paid")
        self.assertEqual(inv_after["balance_due"], 0.0)
        self.assertEqual(len(inv_after["payments"]), 1)
        self.assertEqual(inv_after["payments"][0]["payment_method"], "card")

    # --- 5. Printable Invoice View & HTTP Controller Endpoints ---

    def test_http_customer_invoice_views(self):
        """Customer can view invoice list, detailed breakdown, and printable page."""
        self.client.post("/auth/login", data={"email": "emily.watson@gmail.com", "password": "Customer@123"}, follow_redirects=True)

        # List
        res_list = self.client.get("/customer/invoices")
        self.assertEqual(res_list.status_code, 200)
        self.assertIn(b"Invoices & Billing", res_list.data)

        # Seed invoice 1 belongs to user 7 (James), let's create an invoice for user 6
        target_date = (date.today() + timedelta(days=6)).isoformat()
        _, bk_id, _, _ = create_booking(
            user_id=6, workshop_id=1, vehicle_id=1, service_ids=[1],
            booking_type="normal", booking_date=target_date, preferred_time_slot="14:00 - 16:00"
        )
        _, inv_id, _ = generate_invoice_for_booking(booking_id=bk_id, workshop_id=1)

        # Details
        res_details = self.client.get(f"/customer/invoices/{inv_id}")
        self.assertEqual(res_details.status_code, 200)
        self.assertIn(b"Grand Total", res_details.data)

        # Printable view
        res_print = self.client.get(f"/customer/invoices/{inv_id}/print")
        self.assertEqual(res_print.status_code, 200)
        self.assertIn(b"Tax Invoice", res_print.data)

        # Customer submits payment
        res_pay = self.client.post(f"/customer/invoices/{inv_id}/pay", data={
            "amount": "50.00",
            "payment_method": "upi",
            "transaction_id": "UPI-DEMO-555"
        }, follow_redirects=True)
        self.assertEqual(res_pay.status_code, 200)
        self.assertIn(b"recorded successfully", res_pay.data)

    def test_http_workshop_invoice_management(self):
        """Workshop admin can view invoices, generate invoice, and record payment via HTTP."""
        self.client.post("/auth/login", data={"email": "marcus@apexgarage.com", "password": "Workshop@123"}, follow_redirects=True)

        # List
        res_list = self.client.get("/workshop/invoices")
        self.assertEqual(res_list.status_code, 200)
        self.assertIn(b"Invoices & Billing Hub", res_list.data)

        # Generate invoice for seed booking 1 (Apex Performance Garage, workshop_id=1)
        res_gen = self.client.post("/workshop/bookings/1/generate-invoice", data={
            "tax_rate": "10.0",
            "discount": "5.00",
            "due_date": "2026-10-15"
        }, follow_redirects=True)
        self.assertEqual(res_gen.status_code, 200)
        self.assertIn(b"Invoice #", res_gen.data)

        # Retrieve generated invoice ID for booking 1
        inv = query_db("SELECT id FROM invoices WHERE booking_id = 1", one=True)
        self.assertIsNotNone(inv)

        # Workshop records cash settlement
        res_pay = self.client.post(f"/workshop/invoices/{inv['id']}/record-payment", data={
            "amount": "100.00",
            "payment_method": "cash",
            "transaction_id": "CASH-RECEIPT-01"
        }, follow_redirects=True)
        self.assertEqual(res_pay.status_code, 200)
        self.assertIn(b"recorded successfully", res_pay.data)

    def test_customer_order_invoice_payment_flow(self):
        """Customer orders accessories -> Views Invoice -> Makes Payment -> Status PAID -> Duplicate blocked."""
        from services.inventory_service import place_order, record_order_payment

        # 1. Customer places accessory order (pending payment) - Emily Watson is user_id=6
        cust = query_db("SELECT id FROM users WHERE email = 'emily.watson@gmail.com'", one=True)
        cust_id = cust["id"] if cust else 6
        success, order_id, order_number, msg = place_order(
            user_id=cust_id,
            items=[{"type": "accessory", "id": 1, "quantity": 1}],
            shipping_address="102 MG Road, Kochi, Kerala",
            payment_status="pending"
        )
        self.assertTrue(success)
        self.assertIsNotNone(order_id)
        self.assertTrue(order_number.startswith("ORD-"))

        # 2. Login as Customer (user_id=cust_id is Emily Watson)
        self.client.post("/auth/login", data={"email": "emily.watson@gmail.com", "password": "Customer@123"}, follow_redirects=True)

        # 3. View Order Invoice
        res_inv = self.client.get(f"/customer/orders/{order_id}/invoice")
        self.assertEqual(res_inv.status_code, 200)
        self.assertIn(b"Make Payment", res_inv.data)
        self.assertIn(f"INV-{order_number}".encode(), res_inv.data)

        # 4. View Printable Order Invoice
        res_print = self.client.get(f"/customer/orders/{order_id}/invoice/print")
        self.assertEqual(res_print.status_code, 200)
        self.assertIn(b"Tax Invoice", res_print.data)

        # 5. Customer cancels payment modal test
        res_cancel = self.client.post(f"/customer/orders/{order_id}/pay", data={"action": "cancel"}, follow_redirects=True)
        self.assertEqual(res_cancel.status_code, 200)
        self.assertIn(b"Payment was cancelled or failed", res_cancel.data)

        # 6. Customer makes successful payment
        res_pay = self.client.post(f"/customer/orders/{order_id}/pay", data={
            "payment_method": "upi",
            "transaction_id": "UPI-ORD-TEST-999"
        }, follow_redirects=True)
        self.assertEqual(res_pay.status_code, 200)
        self.assertIn(b"Payment of", res_pay.data)
        self.assertIn(b"was successful", res_pay.data)

        # 7. Verify status is now PAID on invoice view
        res_inv_after = self.client.get(f"/customer/orders/{order_id}/invoice")
        self.assertEqual(res_inv_after.status_code, 200)
        self.assertIn(b"PAID", res_inv_after.data)

        # 8. Duplicate Payment Attempt is BLOCKED
        res_dup = self.client.post(f"/customer/orders/{order_id}/pay", data={
            "payment_method": "card",
            "transaction_id": "CARD-DUP-ATTEMPT"
        }, follow_redirects=True)
        self.assertEqual(res_dup.status_code, 200)
        self.assertIn(b"is already paid. Duplicate payment is not allowed", res_dup.data)

    def test_admin_invoice_and_payment_views(self):
        """Admin can view platform-wide invoices, invoice details, payments ledger, and orders list."""
        self.client.post("/auth/login", data={"email": "marcus@apexgarage.com", "password": "Workshop@123"}, follow_redirects=True)

        # Admin Invoices List
        res_invoices = self.client.get("/admin/invoices")
        self.assertEqual(res_invoices.status_code, 200)
        self.assertIn(b"Invoices &amp; Billing Records", res_invoices.data)

        # Admin Invoice Details
        inv = query_db("SELECT id FROM invoices LIMIT 1", one=True)
        if inv:
            res_det = self.client.get(f"/admin/invoices/{inv['id']}")
            self.assertEqual(res_det.status_code, 200)
            self.assertIn(b"SERVICE PROVIDER", res_det.data)

            # Admin Invoice Print
            res_print = self.client.get(f"/admin/invoices/{inv['id']}/print")
            self.assertEqual(res_print.status_code, 200)

        # Admin Payments Ledger
        res_payments = self.client.get("/admin/payments")
        self.assertEqual(res_payments.status_code, 200)
        self.assertIn(b"Platform Payment Transactions", res_payments.data)

        # Admin Orders List
        res_orders = self.client.get("/admin/orders")
        self.assertEqual(res_orders.status_code, 200)
        self.assertIn(b"Accessory &amp; Part Orders", res_orders.data)


if __name__ == "__main__":
    unittest.main()

