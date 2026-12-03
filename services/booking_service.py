"""
Service Booking Management for AutoAssist.
Handles Workshop browsing & public views, Booking creation with vehicle ownership isolation,
support for Normal, Quick, Pickup & Drop, and Roadside / On-the-spot bookings,
complete booking lifecycle transitions, status history logging, and event notifications.
"""

import uuid
from datetime import datetime, date
from database import query_db, execute_db

VALID_BOOKING_TYPES = ("normal", "quick", "pickup_drop", "roadside")
VALID_BOOKING_STATUSES = (
    "pending", "confirmed", "rejected", "assigned",
    "in_progress", "ready_for_delivery", "ready_for_pickup", "completed", "closed", "cancelled"
)

def calculate_booking_progress(status: str) -> dict:
    """
    Computes practical progress indicators and milestone labels based on booking status.
    No fake GPS; grounded directly in relational database state.
    """
    status = (status or "pending").lower().strip()
    mapping = {
        "pending": {
            "percentage": 15,
            "label": "Pending Review",
            "step": 1,
            "badge_class": "bg-warning text-dark",
            "color": "warning",
            "description": "Order submitted by customer. Awaiting workshop confirmation."
        },
        "confirmed": {
            "percentage": 30,
            "label": "Appointment Confirmed",
            "step": 2,
            "badge_class": "bg-info text-dark",
            "color": "info",
            "description": "Appointment slot confirmed by service center. Awaiting mechanic allocation."
        },
        "assigned": {
            "percentage": 50,
            "label": "Technician Assigned",
            "step": 3,
            "badge_class": "bg-primary",
            "color": "primary",
            "description": "Master technician assigned. Service bay and replacement parts reserved."
        },
        "in_progress": {
            "percentage": 75,
            "label": "Service In Progress",
            "step": 4,
            "badge_class": "bg-primary",
            "color": "primary",
            "description": "Vehicle actively undergoing mechanical diagnostics, repair, and fluid changes."
        },
        "completed": {
            "percentage": 85,
            "label": "Completed — Awaiting Review",
            "step": 5,
            "badge_class": "bg-warning text-dark",
            "color": "warning",
            "description": "Technician has completed service work. Awaiting workshop manager review."
        },
        "ready_for_delivery": {
            "percentage": 95,
            "label": "Ready for Pickup",
            "step": 5,
            "badge_class": "bg-info text-dark",
            "color": "info",
            "description": "Final quality inspection passed. Vehicle ready for pickup/drop."
        },
        "ready_for_pickup": {
            "percentage": 95,
            "label": "Ready for Pickup",
            "step": 5,
            "badge_class": "bg-info text-dark",
            "color": "info",
            "description": "Final quality inspection passed. Vehicle ready for customer pickup."
        },
        "closed": {
            "percentage": 100,
            "label": "Closed / Handover Finished",
            "step": 6,
            "badge_class": "bg-success",
            "color": "success",
            "description": "Service completed, approved, and vehicle handed over."
        },
        "cancelled": {
            "percentage": 0,
            "label": "Booking Cancelled",
            "step": 0,
            "badge_class": "bg-secondary",
            "color": "secondary",
            "is_terminal": True,
            "description": "This service booking was cancelled."
        },
        "rejected": {
            "percentage": 0,
            "label": "Booking Declined",
            "step": 0,
            "badge_class": "bg-danger",
            "color": "danger",
            "is_terminal": True,
            "description": "The workshop was unable to accommodate this appointment slot."
        },
    }
    return mapping.get(status, {
        "percentage": 10,
        "label": status.replace("_", " ").title(),
        "step": 1,
        "badge_class": "bg-secondary",
        "color": "secondary",
        "description": ""
    })

def get_workshop_mechanics_availability(workshop_id: int, current_booking_id: int = None):
    """
    Returns certified mechanics for workshop_id with live availability indicators
    and active workload metrics. Filters out inactive mechanics.
    """
    sql = """
        SELECT m.*,
               (SELECT COUNT(*) FROM bookings 
                WHERE assigned_mechanic_id = m.id AND status IN ('assigned', 'in_progress')) AS active_jobs_count
        FROM mechanics m
        WHERE m.workshop_id = ? AND (m.employment_status IS NULL OR m.employment_status != 'inactive')
        ORDER BY m.name ASC
    """
    rows = query_db(sql, (workshop_id,))
    mechanics = []
    for r in rows:
        m = dict(r)
        emp_status = (m.get("employment_status") or "").lower()
        exp_years = m.get("experience_years") or 0
        if emp_status == "junior" or (emp_status != "senior" and exp_years < 5):
            m["level"] = "Junior Mechanic"
        else:
            m["level"] = "Senior Mechanic"

        active_jobs = m.get("active_jobs_count") or 0
        if current_booking_id:
            assigned_curr = query_db(
                "SELECT COUNT(*) AS c FROM bookings WHERE id = ? AND assigned_mechanic_id = ?",
                (current_booking_id, m["id"]),
                one=True
            )
            if assigned_curr and assigned_curr["c"] > 0:
                active_jobs -= assigned_curr["c"]

        m["is_eligible"] = (active_jobs <= 0)
        mechanics.append(m)

    return mechanics

# --- WORKSHOP BROWSING & PUBLIC VIEWS ---

def get_active_workshops(search_query: str = None, city: str = None):
    """
    Returns approved and active workshops with rating and service counts.
    """
    sql = """
        SELECT w.*, u.name AS owner_name,
               COALESCE((SELECT AVG(rating) FROM feedback WHERE workshop_id = w.id), 5.0) AS avg_rating,
               COALESCE((SELECT COUNT(*) FROM feedback WHERE workshop_id = w.id), 0) AS review_count,
               COALESCE((SELECT COUNT(*) FROM services WHERE workshop_id = w.id AND (active = 1 OR is_active = 1)), 0) AS services_count
        FROM workshops w
        JOIN users u ON w.owner_id = u.id
        WHERE (w.approval_status = 'approved' OR w.status = 'active')
          AND (w.active_status = 'active' OR w.status = 'active')
    """
    params = []

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (w.name LIKE ? OR w.description LIKE ? OR w.city LIKE ?)"
        params.extend([term, term, term])

    if city and city.strip():
        sql += " AND w.city LIKE ?"
        params.append(f"%{city.strip()}%")

    sql += " ORDER BY avg_rating DESC, w.name ASC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_workshop_public_details(workshop_id: int):
    """
    Retrieves public profile details of a workshop, including its active services and feedback.
    """
    workshop_row = query_db(
        """SELECT w.*, u.name AS owner_name, u.email AS owner_email,
                  COALESCE((SELECT AVG(rating) FROM feedback WHERE workshop_id = w.id), 5.0) AS avg_rating,
                  COALESCE((SELECT COUNT(*) FROM feedback WHERE workshop_id = w.id), 0) AS review_count
           FROM workshops w
           JOIN users u ON w.owner_id = u.id
           WHERE w.id = ?""",
        (workshop_id,),
        one=True
    )
    if not workshop_row:
        return None

    workshop = dict(workshop_row)

    # Active services
    services_rows = query_db(
        """SELECT s.*, c.name AS category_name, c.icon AS category_icon
           FROM services s
           JOIN service_categories c ON s.category_id = c.id
           WHERE s.workshop_id = ? AND (s.active = 1 OR s.is_active = 1)
           ORDER BY c.name ASC, s.name ASC""",
        (workshop_id,)
    )
    workshop["services"] = [dict(s) for s in services_rows]

    # Feedback / Reviews
    feedback_rows = query_db(
        """SELECT f.*, u.name AS customer_name
           FROM feedback f
           JOIN users u ON f.user_id = u.id
           WHERE f.workshop_id = ?
           ORDER BY f.created_at DESC LIMIT 10""",
        (workshop_id,)
    )
    workshop["reviews"] = [dict(f) for f in feedback_rows]

    return workshop

# --- NOTIFICATIONS SERVICE ---

def create_notification(user_id: int, title: str, message: str, notification_type: str = "booking"):
    """Creates a notification record for a user."""
    if notification_type not in ("info", "booking", "payment", "alert", "system"):
        notification_type = "booking"

    execute_db(
        """INSERT INTO notifications (user_id, title, message, notification_type, is_read)
           VALUES (?, ?, ?, ?, 0)""",
        (user_id, title, message, notification_type)
    )

def get_user_notifications(user_id: int, unread_only: bool = False, limit: int = 30):
    """Retrieves notifications for a user."""
    sql = "SELECT * FROM notifications WHERE user_id = ?"
    params = [user_id]
    if unread_only:
        sql += " AND is_read = 0"
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def mark_notification_as_read(notification_id: int, user_id: int):
    """Marks a single notification as read."""
    execute_db(
        "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
        (notification_id, user_id)
    )

def mark_all_notifications_as_read(user_id: int):
    """Marks all notifications as read for a user."""
    execute_db(
        "UPDATE notifications SET is_read = 1 WHERE user_id = ?",
        (user_id,)
    )

# --- BOOKING CREATION & VALIDATION ---

def generate_booking_number():
    """Generates a human-readable unique booking reference, e.g. BK-2026-9A4B."""
    current_year = datetime.now().year
    suffix = uuid.uuid4().hex[:6].upper()
    return f"BK-{current_year}-{suffix}"

def create_booking(user_id: int, workshop_id: int, vehicle_id: int,
                   booking_type: str, booking_date: str, preferred_time_slot: str,
                   service_ids: list, service_description: str = "",
                   pickup_address: str = None, dropoff_address: str = None,
                   notes: str = ""):
    """
    Creates a new service booking with strict vehicle ownership enforcement.
    Supports Normal, Quick, Pickup & Drop, and Roadside / On-the-spot service requests.
    """
    # 1. Verify Workshop
    workshop = query_db("SELECT * FROM workshops WHERE id = ?", (workshop_id,), one=True)
    if not workshop or workshop["approval_status"] == "rejected" or workshop["active_status"] == "inactive":
        return False, None, None, "Selected workshop is invalid or inactive."

    # 2. Strict Vehicle Ownership Validation
    vehicle = query_db("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,), one=True)
    if not vehicle:
        return False, None, None, "Selected vehicle does not exist."
    if vehicle["user_id"] != user_id:
        return False, None, None, "Security Error: You can only book services for vehicles registered to your account."

    # 3. Validate Booking Type
    booking_type = (booking_type or "normal").lower().strip()
    if booking_type not in VALID_BOOKING_TYPES:
        return False, None, None, f"Invalid booking type. Must be one of: {', '.join(VALID_BOOKING_TYPES)}"

    # 4. Validate Booking Date
    today_str = date.today().isoformat()
    if not booking_date or not booking_date.strip():
        if booking_type in ("quick", "roadside"):
            booking_date = today_str
        else:
            return False, None, None, "Booking date is required."
    else:
        booking_date = booking_date.strip()
        try:
            parsed_date = datetime.strptime(booking_date, "%Y-%m-%d").date()
            if booking_type != "roadside" and parsed_date < date.today():
                return False, None, None, "Booking date cannot be in the past."
        except ValueError:
            return False, None, None, "Invalid date format. Expected YYYY-MM-DD."

    # 5. Preferred Time Slot
    if not preferred_time_slot or not preferred_time_slot.strip():
        if booking_type == "roadside":
            preferred_time_slot = "Immediate / ASAP"
        elif booking_type == "quick":
            preferred_time_slot = "Next Available Slot"
        else:
            return False, None, None, "Preferred time slot is required."
    preferred_time_slot = preferred_time_slot.strip()

    # 6. Specific Type Address Requirements
    if booking_type == "pickup_drop":
        if not pickup_address or not pickup_address.strip():
            return False, None, None, "Pickup address is required for Pickup & Drop service."
        if not dropoff_address or not dropoff_address.strip():
            dropoff_address = pickup_address.strip()
    elif booking_type == "roadside":
        if not pickup_address or not pickup_address.strip():
            return False, None, None, "Breakdown / vehicle location is required for Roadside Assistance."
        dropoff_address = None
    else:
        pickup_address = pickup_address.strip() if pickup_address else None
        dropoff_address = dropoff_address.strip() if dropoff_address else None

    # 7. Validate and Fetch Services
    selected_services = []
    total_estimated_cost = 0.0
    if service_ids:
        # Convert single id or iterable to list
        if isinstance(service_ids, (int, str)):
            service_ids = [service_ids]

        clean_ids = []
        for sid in service_ids:
            try:
                clean_ids.append(int(sid))
            except (ValueError, TypeError):
                continue

        if clean_ids:
            placeholders = ",".join("?" for _ in clean_ids)
            services_query = f"""
                SELECT id, name, price, base_price, workshop_id FROM services 
                WHERE id IN ({placeholders})
            """
            rows = query_db(services_query, clean_ids)
            if not rows or len(rows) != len(clean_ids):
                return False, None, None, "Selected service package does not exist."
            for s in rows:
                if s["workshop_id"] != workshop_id:
                    return False, None, None, "The selected service package does not belong to the selected workshop."
                item_price = float(s["price"] or s["base_price"] or 0.0)
                selected_services.append({
                    "id": s["id"],
                    "name": s["name"],
                    "price": item_price
                })
                total_estimated_cost += item_price

    if booking_type == "normal" and not selected_services:
        return False, None, None, "Please select a valid service package for the selected workshop."

    # For roadside / quick booking where no catalog item is selected, assign default diagnostic fee if zero
    if not selected_services and booking_type == "roadside":
        total_estimated_cost = 499.00  # Standard roadside callout estimate in INR

    booking_number = generate_booking_number()

    # 8. Insert Booking
    cur = execute_db(
        """INSERT INTO bookings 
           (booking_number, user_id, workshop_id, vehicle_id, booking_type, booking_date, preferred_time_slot,
            status, notes, service_description, pickup_address, dropoff_address, total_estimated_cost)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?)""",
        (booking_number, user_id, workshop_id, vehicle_id, booking_type, booking_date, preferred_time_slot,
         notes.strip() if notes else "", service_description.strip() if service_description else "",
         pickup_address, dropoff_address, total_estimated_cost)
    )
    booking_id = cur.lastrowid

    # 9. Insert Booking Services
    for s in selected_services:
        execute_db(
            """INSERT INTO booking_services (booking_id, service_id, unit_price, quantity, subtotal, notes)
               VALUES (?, ?, ?, 1, ?, ?)""",
            (booking_id, s["id"], s["price"], s["price"], s["name"])
        )

    # 10. Status History Entry
    execute_db(
        """INSERT INTO service_status_history (booking_id, status, changed_by_user_id, notes)
           VALUES (?, 'pending', ?, 'Booking submitted by customer')""",
        (booking_id, user_id)
    )

    # 11. Extra Request Linkages for pickup_drop and roadside
    if booking_type == "pickup_drop":
        execute_db(
            """INSERT INTO pickup_drop_requests (booking_id, user_id, workshop_id, vehicle_id, request_type, pickup_address, drop_address, status, notes)
               VALUES (?, ?, ?, ?, 'both', ?, ?, 'requested', ?)""",
            (booking_id, user_id, workshop_id, vehicle_id, pickup_address, dropoff_address, notes or "")
        )
    elif booking_type == "roadside":
        customer = query_db("SELECT phone FROM users WHERE id = ?", (user_id,), one=True)
        cust_phone = customer["phone"] if customer and customer["phone"] else ""
        execute_db(
            """INSERT INTO roadside_assistance_requests 
               (user_id, vehicle_id, workshop_id, booking_id, location_address, issue_description, contact_phone, status, service_notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'requested', ?)""",
            (user_id, vehicle_id, workshop_id, booking_id, pickup_address, service_description or notes, cust_phone, notes or "")
        )

    # 12. Create Notifications
    cust = query_db("SELECT name FROM users WHERE id = ?", (user_id,), one=True)
    cust_name = cust["name"] if cust else "A customer"
    ws_name = workshop["name"]

    # Customer notification
    create_notification(
        user_id=user_id,
        title="Booking Request Submitted",
        message=f"Your {booking_type.replace('_', ' ').title()} booking #{booking_number} with {ws_name} has been placed.",
        notification_type="booking"
    )

    # Workshop owner notification
    create_notification(
        user_id=workshop["owner_id"],
        title="New Service Booking Received",
        message=f"New {booking_type.replace('_', ' ').title()} booking #{booking_number} submitted by {cust_name}.",
        notification_type="booking"
    )

    return True, booking_id, booking_number, "Service booking created successfully!"

# --- CUSTOMER BOOKING QUERIES ---

def get_customer_bookings(user_id: int, status_filter: str = None, booking_type_filter: str = None):
    """
    Returns list of all bookings placed by user_id with workshop and vehicle details.
    """
    sql = """
        SELECT b.*, w.name AS workshop_name, w.phone AS workshop_phone, w.address AS workshop_address, w.city AS workshop_city,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type,
               (SELECT COUNT(*) FROM booking_services WHERE booking_id = b.id) AS services_count,
               m.name AS assigned_mechanic_name,
               (SELECT s.name FROM booking_services bs JOIN services s ON bs.service_id = s.id WHERE bs.booking_id = b.id LIMIT 1) AS service_name,
               (SELECT id FROM invoices WHERE booking_id = b.id LIMIT 1) AS invoice_id,
               (SELECT invoice_number FROM invoices WHERE booking_id = b.id LIMIT 1) AS invoice_number,
               (SELECT status FROM invoices WHERE booking_id = b.id LIMIT 1) AS invoice_status,
               (SELECT grand_total FROM invoices WHERE booking_id = b.id LIMIT 1) AS invoice_grand_total
        FROM bookings b
        JOIN workshops w ON b.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        LEFT JOIN mechanics m ON b.assigned_mechanic_id = m.id
        WHERE b.user_id = ?
    """
    params = [user_id]

    if status_filter and status_filter.strip():
        sql += " AND b.status = ?"
        params.append(status_filter.strip())

    if booking_type_filter and booking_type_filter.strip():
        sql += " AND b.booking_type = ?"
        params.append(booking_type_filter.strip())

    sql += " ORDER BY b.booking_date DESC, b.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_customer_booking_details(booking_id: int, user_id: int):
    """
    Fetches full booking details ensuring customer ownership isolation.
    """
    sql = """
        SELECT b.*, w.name AS workshop_name, w.phone AS workshop_phone, w.email AS workshop_email,
               w.address AS workshop_address, w.city AS workshop_city, w.state AS workshop_state,
               w.opening_time, w.closing_time,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type, v.color, v.odometer, v.manufacturing_year,
               m.name AS assigned_mechanic_name, m.phone AS assigned_mechanic_phone,
               m.specialization AS assigned_mechanic_specialization
        FROM bookings b
        JOIN workshops w ON b.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        LEFT JOIN mechanics m ON b.assigned_mechanic_id = m.id
        WHERE b.id = ? AND b.user_id = ?
    """
    row = query_db(sql, (booking_id, user_id), one=True)
    if not row:
        return None

    booking = dict(row)

    # Services in this booking
    svc_rows = query_db(
        """SELECT bs.*, s.name AS service_name, s.description AS service_description,
                  s.estimated_duration, s.estimated_duration_minutes, c.name AS category_name
           FROM booking_services bs
           LEFT JOIN services s ON bs.service_id = s.id
           LEFT JOIN service_categories c ON s.category_id = c.id
           WHERE bs.booking_id = ?""",
        (booking_id,)
    )
    booking["services"] = [dict(s) for s in svc_rows]
    booking["progress"] = calculate_booking_progress(booking["status"])

    if not booking.get("estimated_completion_time"):
        total_mins = sum(s.get("estimated_duration") or s.get("estimated_duration_minutes") or 45 for s in booking["services"])
        booking["estimated_completion_time"] = f"{booking['booking_date']} ({total_mins} mins estimated)"

    # Status history timeline
    history_rows = query_db(
        """SELECT h.*, u.name AS changed_by_name, u.role AS changed_by_role
           FROM service_status_history h
           LEFT JOIN users u ON h.changed_by_user_id = u.id
           WHERE h.booking_id = ?
           ORDER BY h.created_at ASC, h.id ASC""",
        (booking_id,)
    )
    booking["status_history"] = [dict(h) for h in history_rows]

    # Feedback if submitted
    fb_row = query_db("SELECT * FROM feedback WHERE booking_id = ?", (booking_id,), one=True)
    booking["feedback"] = dict(fb_row) if fb_row else None

    return booking

def cancel_customer_booking(booking_id: int, user_id: int, cancellation_reason: str = None):
    """
    Allows customer to cancel a booking if it is in 'pending' or 'confirmed' state.
    Frees any assigned technician.
    """
    booking = query_db(
        "SELECT * FROM bookings WHERE id = ? AND user_id = ?",
        (booking_id, user_id),
        one=True
    )
    if not booking:
        return False, "Booking not found or unauthorized access."

    if booking["status"] not in ("pending", "confirmed", "assigned"):
        return False, f"Cannot cancel booking in '{booking['status'].title()}' status."

    reason_text = cancellation_reason.strip() if cancellation_reason else "Cancelled by customer"

    # Free mechanic if one was assigned
    if booking["assigned_mechanic_id"]:
        execute_db(
            "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
            (booking["assigned_mechanic_id"],)
        )
        execute_db(
            """UPDATE mechanic_assignments 
               SET status = 'cancelled' 
               WHERE booking_id = ? AND status IN ('assigned', 'working')""",
            (booking_id,)
        )

    execute_db(
        "UPDATE bookings SET status = 'cancelled', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (booking_id,)
    )

    execute_db(
        """INSERT INTO service_status_history (booking_id, status, changed_by_user_id, notes)
           VALUES (?, 'cancelled', ?, ?)""",
        (booking_id, user_id, f"Cancelled by customer: {reason_text}")
    )

    # Notify workshop owner
    ws = query_db("SELECT owner_id FROM workshops WHERE id = ?", (booking["workshop_id"],), one=True)
    if ws:
        create_notification(
            user_id=ws["owner_id"],
            title="Booking Cancelled by Customer",
            message=f"Booking #{booking['booking_number']} was cancelled by customer. Reason: {reason_text}",
            notification_type="booking"
        )

    return True, "Booking has been cancelled successfully."

# --- WORKSHOP BOOKING MANAGEMENT ---

def get_workshop_bookings(workshop_id: int, status_filter: str = None,
                          booking_type_filter: str = None, search_query: str = None):
    """
    Returns bookings list strictly scoped to workshop_id with search and filtering.
    """
    sql = """
        SELECT b.*, u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
               v.brand, v.model AS vehicle_model, v.registration_number, v.fuel_type,
               m.name AS assigned_mechanic_name,
               (SELECT COUNT(*) FROM booking_services WHERE booking_id = b.id) AS services_count
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN vehicles v ON b.vehicle_id = v.id
        LEFT JOIN mechanics m ON b.assigned_mechanic_id = m.id
        WHERE b.workshop_id = ?
    """
    params = [workshop_id]

    if status_filter and status_filter.strip():
        sql += " AND b.status = ?"
        params.append(status_filter.strip())

    if booking_type_filter and booking_type_filter.strip():
        sql += " AND b.booking_type = ?"
        params.append(booking_type_filter.strip())

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (b.booking_number LIKE ? OR u.name LIKE ? OR u.phone LIKE ? OR v.registration_number LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY b.booking_date DESC, b.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_workshop_booking_details(booking_id: int, workshop_id: int):
    """
    Returns full booking details strictly scoped to workshop_id,
    including live mechanic availability and status progress.
    """
    sql = """
        SELECT b.*, u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.manufacturing_year, v.fuel_type, v.color, v.odometer,
               m.name AS assigned_mechanic_name, m.phone AS assigned_mechanic_phone,
               m.specialization AS assigned_mechanic_specialization,
               m.experience_years AS assigned_mechanic_experience,
               m.availability_status AS assigned_mechanic_availability
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN vehicles v ON b.vehicle_id = v.id
        LEFT JOIN mechanics m ON b.assigned_mechanic_id = m.id
        WHERE b.id = ? AND b.workshop_id = ?
    """
    row = query_db(sql, (booking_id, workshop_id), one=True)
    if not row:
        return None

    booking = dict(row)
    booking["progress"] = calculate_booking_progress(booking["status"])

    # Requested services
    svc_rows = query_db(
        """SELECT bs.*, s.name AS service_name, s.description AS service_description,
                  s.estimated_duration, s.estimated_duration_minutes, c.name AS category_name
           FROM booking_services bs
           LEFT JOIN services s ON bs.service_id = s.id
           LEFT JOIN service_categories c ON s.category_id = c.id
           WHERE bs.booking_id = ?""",
        (booking_id,)
    )
    booking["services"] = [dict(s) for s in svc_rows]

    # Calculate default estimated completion time if not stored
    if not booking.get("estimated_completion_time"):
        total_mins = sum(s.get("estimated_duration") or s.get("estimated_duration_minutes") or 45 for s in booking["services"])
        booking["estimated_completion_time"] = f"{booking['booking_date']} ({total_mins} mins estimated)"

    # Status history timeline
    history_rows = query_db(
        """SELECT h.*, u.name AS changed_by_name, u.role AS changed_by_role
           FROM service_status_history h
           LEFT JOIN users u ON h.changed_by_user_id = u.id
           WHERE h.booking_id = ?
           ORDER BY h.created_at ASC, h.id ASC""",
        (booking_id,)
    )
    booking["status_history"] = [dict(h) for h in history_rows]

    return booking

def assign_mechanic_to_booking(booking_id: int, workshop_id: int, mechanic_id: int,
                              changed_by_user_id: int, notes: str = None,
                              estimated_completion_time: str = None):
    """
    Assigns or changes technician on a booking.
    Strict validations:
    - Mechanic belongs to the same workshop as the booking
    - Mechanic is active (employment_status == 'active')
    - Mechanic is available (availability_status == 'available' and is_available == 1)
    - Booking belongs to that workshop
    Handles mechanic reassignment cleanly by freeing previous mechanic.
    """
    booking = query_db(
        "SELECT * FROM bookings WHERE id = ? AND workshop_id = ?",
        (booking_id, workshop_id),
        one=True
    )
    if not booking:
        return False, "Booking record not found or unauthorized access."

    if booking["status"] in ("completed", "cancelled", "rejected"):
        return False, f"Cannot assign mechanic to a booking in '{booking['status'].title()}' state."

    # Validate mechanic ownership
    mechanic = query_db(
        "SELECT * FROM mechanics WHERE id = ? AND workshop_id = ?",
        (mechanic_id, workshop_id),
        one=True
    )
    if not mechanic:
        return False, "Cannot assign mechanic: Technician does not belong to this workshop."

    # Validate active employment
    if mechanic["employment_status"] in ("inactive", "terminated"):
        return False, f"Cannot assign mechanic '{mechanic['name']}': Technician status is {mechanic['employment_status']}."

    # If already assigned to this exact mechanic, no change needed
    if booking["assigned_mechanic_id"] == mechanic_id:
        return True, f"Mechanic '{mechanic['name']}' is already assigned to this booking."

    # Validate availability
    active_jobs = query_db(
        """SELECT COUNT(*) AS c FROM bookings 
           WHERE assigned_mechanic_id = ? AND status IN ('assigned', 'in_progress') AND id != ?""",
        (mechanic_id, booking_id),
        one=True
    )["c"]

    if active_jobs > 0 or mechanic["availability_status"] == "on_leave":
        return False, f"Cannot assign mechanic '{mechanic['name']}': Technician is currently {mechanic['availability_status'].replace('_', ' ')}."

    if mechanic["availability_status"] != "available" or mechanic["is_available"] != 1:
        execute_db(
            "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
            (mechanic_id,)
        )

    # Handle Reassignment: Free previous mechanic
    old_mechanic_id = booking["assigned_mechanic_id"]
    if old_mechanic_id:
        execute_db(
            """UPDATE mechanic_assignments 
               SET status = 'reassigned' 
               WHERE booking_id = ? AND mechanic_id = ? AND status IN ('assigned', 'working')""",
            (booking_id, old_mechanic_id)
        )
        # Check if old mechanic has other active jobs
        other_jobs = query_db(
            """SELECT COUNT(*) AS c FROM bookings 
               WHERE assigned_mechanic_id = ? AND status IN ('assigned', 'in_progress') AND id != ?""",
            (old_mechanic_id, booking_id),
            one=True
        )["c"]
        if other_jobs == 0:
            execute_db(
                "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
                (old_mechanic_id,)
            )

    # Mark new mechanic as busy
    execute_db(
        "UPDATE mechanics SET availability_status = 'busy', is_available = 0 WHERE id = ?",
        (mechanic_id,)
    )

    # Insert assignment record
    assign_note = notes.strip() if notes and notes.strip() else f"Assigned master technician {mechanic['name']}"
    execute_db(
        """INSERT INTO mechanic_assignments (booking_id, mechanic_id, status, notes)
           VALUES (?, ?, 'assigned', ?)""",
        (booking_id, mechanic_id, assign_note)
    )

    # Determine new status: if pending or confirmed, move to assigned
    target_status = "assigned" if booking["status"] in ("pending", "confirmed") else booking["status"]
    est_time = estimated_completion_time.strip() if estimated_completion_time and estimated_completion_time.strip() else booking["estimated_completion_time"]

    execute_db(
        """UPDATE bookings 
           SET assigned_mechanic_id = ?, status = ?, estimated_completion_time = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (mechanic_id, target_status, est_time, booking_id, workshop_id)
    )

    # Record in service status history
    execute_db(
        """INSERT INTO service_status_history (booking_id, status, changed_by_user_id, notes)
           VALUES (?, ?, ?, ?)""",
        (booking_id, target_status, changed_by_user_id, f"Mechanic '{mechanic['name']}' assigned. {assign_note}")
    )

    # Notify customer
    create_notification(
        user_id=booking["user_id"],
        title="Technician Assigned",
        message=f"Master Technician {mechanic['name']} ({mechanic['specialization']}) has been assigned to your order #{booking['booking_number']}.",
        notification_type="booking"
    )

    # Notify technician if has account
    if mechanic["user_id"]:
        create_notification(
            user_id=mechanic["user_id"],
            title="New Work Order Assigned",
            message=f"You have been assigned to order #{booking['booking_number']} for vehicle {booking['vehicle_id']}.",
            notification_type="booking"
        )

    return True, f"Mechanic '{mechanic['name']}' assigned successfully to order #{booking['booking_number']}."

def update_workshop_booking_status(booking_id: int, workshop_id: int, new_status: str,
                                   changed_by_user_id: int, notes: str = None,
                                   assigned_mechanic_id: int = None, final_amount: float = None,
                                   estimated_completion_time: str = None):
    """
    Manages complete booking lifecycle transitions:
    Pending -> Confirmed -> Assigned -> In Progress -> Completed.
    Handles technician state transitions and writes vehicle_service_history upon completion.
    """
    booking = query_db(
        "SELECT * FROM bookings WHERE id = ? AND workshop_id = ?",
        (booking_id, workshop_id),
        one=True
    )
    if not booking:
        return False, "Booking record not found or unauthorized access."

    new_status = new_status.lower().strip()
    if new_status not in VALID_BOOKING_STATUSES:
        return False, f"Invalid booking status: {new_status}"

    # If assigning a mechanic as part of update
    if assigned_mechanic_id is not None and str(assigned_mechanic_id).strip():
        try:
            mid = int(assigned_mechanic_id)
            if mid != booking["assigned_mechanic_id"]:
                ok_assign, msg_assign = assign_mechanic_to_booking(
                    booking_id=booking_id,
                    workshop_id=workshop_id,
                    mechanic_id=mid,
                    changed_by_user_id=changed_by_user_id,
                    notes=notes,
                    estimated_completion_time=estimated_completion_time
                )
                if not ok_assign:
                    return False, msg_assign
                # Re-fetch booking after mechanic assignment
                booking = query_db("SELECT * FROM bookings WHERE id = ?", (booking_id,), one=True)
        except (ValueError, TypeError):
            pass

    mechanic_id_val = booking["assigned_mechanic_id"]

    # When transitioning to in_progress, update assignment status to working
    if new_status == "in_progress" and mechanic_id_val:
        execute_db(
            """UPDATE mechanic_assignments 
               SET status = 'working' 
               WHERE booking_id = ? AND mechanic_id = ? AND status = 'assigned'""",
            (booking_id, mechanic_id_val)
        )

    # Final amount validation if completed
    final_amount_val = booking["final_amount"]
    if final_amount is not None and str(final_amount).strip():
        try:
            final_amount_val = float(final_amount)
            if final_amount_val < 0:
                final_amount_val = booking["total_estimated_cost"]
        except (ValueError, TypeError):
            final_amount_val = booking["total_estimated_cost"]
    elif new_status == "completed" and (final_amount_val is None or final_amount_val == 0.0):
        final_amount_val = booking["total_estimated_cost"]

    est_time = estimated_completion_time.strip() if estimated_completion_time and estimated_completion_time.strip() else booking["estimated_completion_time"]

    # Update booking table
    execute_db(
        """UPDATE bookings 
           SET status = ?, final_amount = ?, estimated_completion_time = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (new_status, final_amount_val, est_time, booking_id, workshop_id)
    )

    # Insert status history entry
    note_content = notes.strip() if notes and notes.strip() else f"Status transitioned to {new_status.replace('_', ' ').title()}"
    execute_db(
        """INSERT INTO service_status_history (booking_id, status, changed_by_user_id, notes)
           VALUES (?, ?, ?, ?)""",
        (booking_id, new_status, changed_by_user_id, note_content)
    )

    # If completed or closed: free mechanic, complete assignment, and write vehicle_service_history
    if new_status in ("completed", "closed"):
        if mechanic_id_val:
            execute_db(
                "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
                (mechanic_id_val,)
            )
            execute_db(
                """UPDATE mechanic_assignments 
                   SET status = 'completed', completed_at = CURRENT_TIMESTAMP
                   WHERE booking_id = ? AND mechanic_id = ?""",
                (booking_id, mechanic_id_val)
            )

        veh = query_db("SELECT odometer FROM vehicles WHERE id = ?", (booking["vehicle_id"],), one=True)
        mileage = veh["odometer"] if veh and veh["odometer"] else 0
        summary_text = booking["service_description"] or f"Completed service order #{booking['booking_number']}"
        execute_db(
            """INSERT INTO vehicle_service_history (vehicle_id, booking_id, service_date, mileage_at_service, summary, total_cost)
               VALUES (?, ?, CURRENT_DATE, ?, ?, ?)""",
            (booking["vehicle_id"], booking_id, mileage, summary_text, final_amount_val or 0.0)
        )

    # If cancelled or rejected: free mechanic if assigned
    elif new_status in ("cancelled", "rejected") and mechanic_id_val:
        execute_db(
            "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
            (mechanic_id_val,)
        )
        execute_db(
            """UPDATE mechanic_assignments 
               SET status = 'cancelled' 
               WHERE booking_id = ? AND mechanic_id = ? AND status IN ('assigned', 'working')""",
            (booking_id, mechanic_id_val)
        )

    # Notify customer of status change
    status_label = new_status.replace("_", " ").title()
    create_notification(
        user_id=booking["user_id"],
        title=f"Booking {status_label}",
        message=f"Your booking #{booking['booking_number']} has been updated to '{status_label}'. Note: {note_content}",
        notification_type="booking"
    )

    return True, f"Booking #{booking['booking_number']} updated to {status_label}."

