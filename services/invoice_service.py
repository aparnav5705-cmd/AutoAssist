"""
Invoice and Payment Service Module for AutoAssist Phase 8.
Handles:
1. Service cost estimation and duration aggregation.
2. Tamper-proof invoice generation with computed subtotal, tax, discount, and grand total.
3. Itemized invoice items creation.
4. Database-grounded payment recording (Cash, UPI, Card, Bank Transfer).
5. Payment status updates and audit trails.
"""

from datetime import date, datetime
from database import query_db, execute_db
from services.booking_service import create_notification

ALLOWED_PAYMENT_METHODS = ("cash", "upi", "card", "bank_transfer", "net_banking")
ALLOWED_PAYMENT_STATUSES = ("pending", "completed", "failed", "refunded")
ALLOWED_INVOICE_STATUSES = ("unpaid", "partially_paid", "paid", "void")

def estimate_service_cost_and_duration(service_ids: list):
    """
    Computes total estimated price and completion duration for a list of service IDs.
    Returns: (total_cost, total_minutes, human_duration)
    """
    if not service_ids:
        return 0.0, 0, "0 mins"

    placeholders = ",".join("?" for _ in service_ids)
    rows = query_db(
        f"""SELECT id, price, base_price, estimated_duration, estimated_duration_minutes 
            FROM services WHERE id IN ({placeholders}) AND active = 1""",
        service_ids
    )

    total_cost = 0.0
    total_minutes = 0

    for r in rows:
        price = float(r["price"] or r["base_price"] or 0.0)
        mins = int(r["estimated_duration_minutes"] or r["estimated_duration"] or 30)
        total_cost += price
        total_minutes += mins

    hours = total_minutes // 60
    remaining_mins = total_minutes % 60
    if hours > 0 and remaining_mins > 0:
        human_duration = f"{hours} hr {remaining_mins} mins"
    elif hours > 0:
        human_duration = f"{hours} hrs"
    else:
        human_duration = f"{remaining_mins} mins"

    return round(total_cost, 2), total_minutes, human_duration

def generate_invoice_for_booking(booking_id: int, workshop_id: int,
                                 tax_rate_percent: float = 10.0,
                                 discount_amount: float = 0.0,
                                 additional_items: list = None,
                                 due_date: str = None):
    """
    Generates a certified invoice for a booking.
    Strict Invariant:
    - User CANNOT manipulate the grand total directly.
    - Grand total is strictly computed on the backend:
      Subtotal = Sum(item.unit_price * item.quantity)
      Tax = Subtotal * (tax_rate / 100)
      Total = Subtotal + Tax - Discount
    """
    booking = query_db(
        """SELECT b.*, u.id AS customer_id, u.name AS customer_name, u.email AS customer_email,
                  w.name AS workshop_name, v.brand, v.model AS vehicle_model, v.registration_number
           FROM bookings b
           JOIN users u ON b.user_id = u.id
           JOIN workshops w ON b.workshop_id = w.id
           JOIN vehicles v ON b.vehicle_id = v.id
           WHERE b.id = ? AND b.workshop_id = ?""",
        (booking_id, workshop_id),
        one=True
    )
    if not booking:
        return False, None, "Booking not found or unauthorized access."

    # Check if invoice already exists
    existing = query_db("SELECT id, invoice_number FROM invoices WHERE booking_id = ?", (booking_id,), one=True)
    if existing:
        return True, existing["id"], f"Invoice {existing['invoice_number']} already exists for this booking."

    # Gather service items from booking_services
    booking_items = query_db(
        """SELECT bs.*, s.name AS service_name
           FROM booking_services bs
           LEFT JOIN services s ON bs.service_id = s.id
           WHERE bs.booking_id = ?""",
        (booking_id,)
    )

    items_to_insert = []
    subtotal = 0.0

    for itm in booking_items:
        desc = itm["service_name"] or itm["notes"] or "Scheduled Service Package"
        qty = int(itm["quantity"] or 1)
        unit_p = float(itm["unit_price"] or 0.0)
        tot_p = round(qty * unit_p, 2)
        subtotal += tot_p
        items_to_insert.append({
            "description": desc,
            "quantity": qty,
            "unit_price": unit_p,
            "total_price": tot_p
        })

    # If no booking_services (e.g. quick diagnostic callout), use booking total_estimated_cost
    if not items_to_insert and booking["total_estimated_cost"] and booking["total_estimated_cost"] > 0:
        base_cost = float(booking["total_estimated_cost"])
        subtotal += base_cost
        items_to_insert.append({
            "description": booking["service_description"] or f"Standard Service Order #{booking['booking_number']}",
            "quantity": 1,
            "unit_price": base_cost,
            "total_price": base_cost
        })

    # Append any verified additional line items (parts, fluids, supplies)
    if additional_items:
        for extra in additional_items:
            desc = extra.get("description", "").strip()
            if not desc:
                continue
            try:
                qty = max(1, int(extra.get("quantity", 1)))
                unit_p = max(0.0, float(extra.get("unit_price", 0.0)))
                tot_p = round(qty * unit_p, 2)
                subtotal += tot_p
                items_to_insert.append({
                    "description": desc,
                    "quantity": qty,
                    "unit_price": unit_p,
                    "total_price": tot_p
                })
            except (ValueError, TypeError):
                continue

    # Strictly compute Tax and Grand Total from database components
    subtotal = round(subtotal, 2)
    tax_rate = max(0.0, float(tax_rate_percent or 0.0))
    tax_amount = round(subtotal * (tax_rate / 100.0), 2)

    discount = max(0.0, float(discount_amount or 0.0))
    if discount > (subtotal + tax_amount):
        discount = subtotal + tax_amount

    grand_total = round(subtotal + tax_amount - discount, 2)

    # Generate unique invoice number: INV-YYYY-XXXXX
    year = datetime.now().year
    count_row = query_db("SELECT COUNT(*) AS c FROM invoices", one=True)
    seq = (count_row["c"] or 0) + 1
    invoice_number = f"INV-{year}-{seq:05d}"

    due = due_date.strip() if due_date and due_date.strip() else date.today().isoformat()

    cur = execute_db(
        """INSERT INTO invoices 
           (invoice_number, booking_id, user_id, workshop_id, subtotal, tax_amount, discount_amount, grand_total, status, due_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'unpaid', ?)""",
        (invoice_number, booking_id, booking["user_id"], workshop_id, subtotal, tax_amount, discount, grand_total, due)
    )
    invoice_id = cur.lastrowid

    # Insert items
    for itm in items_to_insert:
        execute_db(
            """INSERT INTO invoice_items (invoice_id, description, quantity, unit_price, total_price)
               VALUES (?, ?, ?, ?, ?)""",
            (invoice_id, itm["description"], itm["quantity"], itm["unit_price"], itm["total_price"])
        )

    # Dispatches notification to customer
    create_notification(
        user_id=booking["user_id"],
        title="Service Bill Issued",
        message=f"Service Bill #{invoice_number} for ₹{grand_total:.2f} has been generated by {booking['workshop_name']}. Please review and settle payment via your customer portal.",
        notification_type="payment"
    )

    return True, invoice_id, f"Service Bill #{invoice_number} generated and sent to customer successfully."

def get_customer_invoices(user_id: int, status_filter: str = None):
    """Fetches all invoices issued to a customer."""
    sql = """
        SELECT i.*, b.booking_number, b.booking_date,
               w.name AS workshop_name, w.phone AS workshop_phone,
               v.brand, v.model AS vehicle_model, v.registration_number,
               (SELECT COUNT(*) FROM invoice_items WHERE invoice_id = i.id) AS items_count,
               (SELECT COALESCE(SUM(amount), 0.0) FROM payments WHERE invoice_id = i.id AND payment_status = 'completed') AS paid_amount
        FROM invoices i
        JOIN bookings b ON i.booking_id = b.id
        JOIN workshops w ON i.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE i.user_id = ?
    """
    params = [user_id]
    if status_filter and status_filter.strip():
        sql += " AND i.status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY i.id DESC"
    rows = query_db(sql, params)
    result = []
    for r in rows:
        d = dict(r)
        d["paid_amount"] = round(float(d.get("paid_amount") or 0.0), 2)
        d["grand_total"] = round(float(d.get("grand_total") or 0.0), 2)
        d["balance_due"] = round(max(0.0, d["grand_total"] - d["paid_amount"]), 2)
        result.append(d)
    return result

def get_customer_invoice_details(invoice_id: int, user_id: int):
    """Fetches full invoice details strictly scoped to customer."""
    sql = """
        SELECT i.*, b.booking_number, b.booking_date, b.booking_type, b.service_description,
               u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
               w.name AS workshop_name, w.email AS workshop_email, w.phone AS workshop_phone,
               w.address AS workshop_address, w.city AS workshop_city, w.state AS workshop_state, w.pincode AS workshop_pincode,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type, v.color, v.odometer,
               m.name AS assigned_mechanic_name
        FROM invoices i
        JOIN bookings b ON i.booking_id = b.id
        JOIN users u ON i.user_id = u.id
        JOIN workshops w ON i.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        LEFT JOIN mechanics m ON b.assigned_mechanic_id = m.id
        WHERE i.id = ? AND i.user_id = ?
    """
    row = query_db(sql, (invoice_id, user_id), one=True)
    if not row:
        return None

    inv = dict(row)
    # Line items
    items = query_db("SELECT * FROM invoice_items WHERE invoice_id = ? ORDER BY id ASC", (invoice_id,))
    inv["items"] = [dict(it) for it in items]
    inv["line_items"] = inv["items"]

    # Payments
    payments = query_db("SELECT * FROM payments WHERE invoice_id = ? ORDER BY id DESC", (invoice_id,))
    inv["payments"] = [dict(p) for p in payments]

    # Calculate balance
    completed_paid = sum(p["amount"] for p in inv["payments"] if p["payment_status"] == "completed")
    inv["paid_amount"] = round(completed_paid, 2)
    inv["balance_due"] = round(max(0.0, inv["grand_total"] - completed_paid), 2)

    completed_payments = [p for p in inv["payments"] if p["payment_status"] == "completed"]
    if completed_payments:
        inv["payment_method"] = completed_payments[0]["payment_method"]
        inv["paid_at"] = inv.get("paid_at") or completed_payments[0]["payment_date"]
        inv["transaction_id"] = completed_payments[0]["transaction_id"]
    else:
        inv["payment_method"] = None

    return inv

def get_workshop_invoices(workshop_id: int, status_filter: str = None):
    """Fetches all invoices issued by a workshop."""
    sql = """
        SELECT i.*, b.booking_number, b.booking_date,
               u.name AS customer_name, u.phone AS customer_phone,
               v.brand, v.model AS vehicle_model, v.registration_number,
               (SELECT COUNT(*) FROM invoice_items WHERE invoice_id = i.id) AS items_count,
               (SELECT COALESCE(SUM(amount), 0.0) FROM payments WHERE invoice_id = i.id AND payment_status = 'completed') AS paid_amount
        FROM invoices i
        JOIN bookings b ON i.booking_id = b.id
        JOIN users u ON i.user_id = u.id
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE i.workshop_id = ?
    """
    params = [workshop_id]
    if status_filter and status_filter.strip():
        sql += " AND i.status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY i.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_workshop_invoice_details(invoice_id: int, workshop_id: int):
    """Fetches full invoice details strictly scoped to workshop."""
    sql = """
        SELECT i.*, b.booking_number, b.booking_date, b.booking_type, b.service_description,
               u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
               w.name AS workshop_name, w.email AS workshop_email, w.phone AS workshop_phone,
               w.address AS workshop_address, w.city AS workshop_city, w.state AS workshop_state, w.pincode AS workshop_pincode,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type, v.color, v.odometer,
               m.name AS assigned_mechanic_name
        FROM invoices i
        JOIN bookings b ON i.booking_id = b.id
        JOIN users u ON i.user_id = u.id
        JOIN workshops w ON i.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        LEFT JOIN mechanics m ON b.assigned_mechanic_id = m.id
        WHERE i.id = ? AND i.workshop_id = ?
    """
    row = query_db(sql, (invoice_id, workshop_id), one=True)
    if not row:
        return None

    inv = dict(row)
    items = query_db("SELECT * FROM invoice_items WHERE invoice_id = ? ORDER BY id ASC", (invoice_id,))
    inv["items"] = [dict(it) for it in items]
    inv["line_items"] = inv["items"]

    payments = query_db("SELECT * FROM payments WHERE invoice_id = ? ORDER BY id DESC", (invoice_id,))
    inv["payments"] = [dict(p) for p in payments]

    completed_paid = sum(p["amount"] for p in inv["payments"] if p["payment_status"] == "completed")
    inv["paid_amount"] = round(completed_paid, 2)
    inv["balance_due"] = round(max(0.0, inv["grand_total"] - completed_paid), 2)

    completed_payments = [p for p in inv["payments"] if p["payment_status"] == "completed"]
    if completed_payments:
        inv["payment_method"] = completed_payments[0]["payment_method"]
        inv["paid_at"] = inv.get("paid_at") or completed_payments[0]["payment_date"]
        inv["transaction_id"] = completed_payments[0]["transaction_id"]
    else:
        inv["payment_method"] = None

    return inv

def record_payment(invoice_id: int, amount: float, payment_method: str,
                   recorded_by_user_id: int = None, transaction_id: str = None,
                   payment_status: str = "completed"):
    """
    Records a payment transaction against an invoice.
    Supported Payment Methods:
    - Cash
    - UPI
    - Card
    - Bank Transfer (or net_banking)
    No fake gateway. Real database transaction recording.
    Updates invoice status to 'paid' or 'partially_paid'.
    """
    invoice = query_db("SELECT * FROM invoices WHERE id = ?", (invoice_id,), one=True)
    if not invoice:
        return False, None, "Invoice record not found."

    method = payment_method.lower().strip()
    if method not in ALLOWED_PAYMENT_METHODS:
        return False, None, f"Invalid payment method: {payment_method}. Must be Cash, UPI, Card, or Bank Transfer."

    status = payment_status.lower().strip()
    if status not in ALLOWED_PAYMENT_STATUSES:
        return False, None, f"Invalid payment status: {payment_status}."

    try:
        pay_amount = float(amount)
        if pay_amount <= 0:
            return False, None, "Payment amount must be greater than zero."
    except (ValueError, TypeError):
        return False, None, "Invalid payment amount format."

    # Generate unique payment reference: PAY-YYYY-XXXXX
    year = datetime.now().year
    p_count = query_db("SELECT COUNT(*) AS c FROM payments", one=True)["c"] or 0
    payment_reference = f"PAY-{year}-{p_count + 1:05d}"

    txn_id = transaction_id.strip() if transaction_id and transaction_id.strip() else f"TXN-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    cur = execute_db(
        """INSERT INTO payments 
           (payment_reference, invoice_id, user_id, amount, payment_method, payment_status, transaction_id)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (payment_reference, invoice_id, invoice["user_id"], pay_amount, method, status, txn_id)
    )
    payment_id = cur.lastrowid

    # If completed payment, check balance and update invoice status
    if status == "completed":
        total_paid_row = query_db(
            "SELECT COALESCE(SUM(amount), 0.0) AS s FROM payments WHERE invoice_id = ? AND payment_status = 'completed'",
            (invoice_id,),
            one=True
        )
        total_paid = float(total_paid_row["s"] or 0.0)

        if total_paid >= invoice["grand_total"]:
            execute_db("UPDATE invoices SET status = 'paid', paid_at = CURRENT_TIMESTAMP, receipt_sent_at = CURRENT_TIMESTAMP WHERE id = ?", (invoice_id,))
        elif total_paid > 0:
            execute_db("UPDATE invoices SET status = 'partially_paid' WHERE id = ?", (invoice_id,))

    # Notifications
    method_name = method.replace("_", " ").title()
    # 1. Notify Customer
    create_notification(
        user_id=invoice["user_id"],
        title="Bill Payment Successful",
        message=f"Your payment of ₹{pay_amount:.2f} via {method_name} for Bill #{invoice['invoice_number']} was successful. Your official paid invoice receipt is ready.",
        notification_type="payment"
    )

    # 2. Notify Workshop Owner
    ws = query_db("SELECT owner_id, name FROM workshops WHERE id = ?", (invoice["workshop_id"],), one=True)
    if ws and ws["owner_id"]:
        cust_row = query_db("SELECT name FROM users WHERE id = ?", (invoice["user_id"],), one=True)
        c_name = cust_row["name"] if cust_row else "Customer"
        create_notification(
            user_id=ws["owner_id"],
            title="Customer Payment Received",
            message=f"Customer {c_name} has completed payment of ₹{pay_amount:.2f} for Bill #{invoice['invoice_number']} via {method_name}.",
            notification_type="payment"
        )

    return True, payment_id, f"Payment #{payment_reference} of ₹{pay_amount:.2f} recorded successfully."

def send_paid_receipt_to_customer(invoice_id: int, workshop_id: int):
    """Workshop explicitly dispatches or resends the official paid invoice receipt to the customer."""
    inv = query_db("SELECT * FROM invoices WHERE id = ? AND workshop_id = ?", (invoice_id, workshop_id), one=True)
    if not inv:
        return False, "Invoice not found or unauthorized access."

    execute_db("UPDATE invoices SET receipt_sent_at = CURRENT_TIMESTAMP WHERE id = ?", (invoice_id,))

    ws = query_db("SELECT name FROM workshops WHERE id = ?", (workshop_id,), one=True)
    ws_name = ws["name"] if ws else "Your Workshop"

    create_notification(
        user_id=inv["user_id"],
        title="Official Paid Invoice & Bill Receipt Issued",
        message=f"Workshop {ws_name} has generated and dispatched your Official Paid Tax Invoice Receipt for Bill #{inv['invoice_number']}. You can download or print it now.",
        notification_type="payment"
    )
    return True, f"Official Paid Invoice Receipt for #{inv['invoice_number']} sent to customer."

# Alias for backwards compatibility
get_invoice_details = get_customer_invoice_details
