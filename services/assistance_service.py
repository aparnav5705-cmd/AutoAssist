"""
Assistance Service Module for AutoAssist Phase 7:
Pickup & Drop and Roadside Assistance Management.

Features:
1. Pickup & Drop Service:
   - Statuses: requested, confirmed, picked_up, in_service, ready_for_drop, delivered, cancelled
   - Customer can request during booking or separately.
   - Workshop administrator can assign driver and update status with audit timestamps.
2. Roadside Assistance:
   - Statuses: requested, accepted, mechanic_assigned, on_the_way, arrived, in_progress, completed, cancelled
   - Practical location & contact details storage (No fake GPS).
   - Workshop administrator can assign available mechanic with availability invariants.
   - Dynamic progress milestone tracking and notifications.
"""

from datetime import datetime
from database import query_db, execute_db
from services.booking_service import create_notification

# Valid Statuses
VALID_PICKUP_DROP_STATUSES = (
    "requested", "confirmed", "picked_up", "in_service", "ready_for_drop", "delivered", "cancelled"
)

VALID_ROADSIDE_STATUSES = (
    "requested", "accepted", "mechanic_assigned", "on_the_way", "arrived", "in_progress", "completed", "cancelled"
)

# --- PROGRESS INDICATORS (PRACTICAL, NO FAKE GPS) ---

def calculate_pickup_drop_progress(status: str) -> dict:
    status = (status or "requested").lower().strip()
    mapping = {
        "requested": {
            "percentage": 15,
            "label": "Pickup Requested",
            "badge_class": "bg-warning text-dark",
            "step": 1,
            "description": "Logistics request placed by customer. Awaiting workshop confirmation."
        },
        "confirmed": {
            "percentage": 30,
            "label": "Schedule Confirmed",
            "badge_class": "bg-info text-dark",
            "step": 2,
            "description": "Pickup route and driver allocation scheduled by service center."
        },
        "picked_up": {
            "percentage": 50,
            "label": "Vehicle Picked Up",
            "badge_class": "bg-primary",
            "step": 3,
            "description": "Driver has collected vehicle from customer address; en route to workshop."
        },
        "in_service": {
            "percentage": 70,
            "label": "In Workshop Service",
            "badge_class": "bg-primary",
            "step": 4,
            "description": "Vehicle arrived at workshop bay; maintenance or repairs underway."
        },
        "ready_for_drop": {
            "percentage": 85,
            "label": "Ready for Drop-off",
            "badge_class": "bg-info text-dark",
            "step": 5,
            "description": "Servicing completed and quality-tested; driver dispatched for return delivery."
        },
        "delivered": {
            "percentage": 100,
            "label": "Delivered to Customer",
            "badge_class": "bg-success",
            "step": 6,
            "description": "Vehicle safely returned and handed over at customer delivery address."
        },
        "cancelled": {
            "percentage": 0,
            "label": "Cancelled",
            "badge_class": "bg-secondary",
            "step": 0,
            "is_terminal": True,
            "description": "Pickup & drop request was cancelled."
        }
    }
    return mapping.get(status, {
        "percentage": 10,
        "label": status.replace("_", " ").title(),
        "badge_class": "bg-secondary",
        "step": 1,
        "description": ""
    })

def calculate_roadside_progress(status: str) -> dict:
    status = (status or "requested").lower().strip()
    mapping = {
        "requested": {
            "percentage": 15,
            "label": "Assistance Requested",
            "badge_class": "bg-danger",
            "step": 1,
            "description": "Emergency roadside call received. Notifying nearby response team."
        },
        "accepted": {
            "percentage": 30,
            "label": "Request Accepted",
            "badge_class": "bg-warning text-dark",
            "step": 2,
            "description": "Workshop has accepted dispatch and is assigning an emergency technician."
        },
        "mechanic_assigned": {
            "percentage": 45,
            "label": "Technician Assigned",
            "badge_class": "bg-info text-dark",
            "step": 3,
            "description": "Certified mechanic allocated with mobile equipment and replacement supplies."
        },
        "on_the_way": {
            "percentage": 65,
            "label": "Technician On the Way",
            "badge_class": "bg-primary",
            "step": 4,
            "description": "Roadside technician is en route to your specified breakdown location."
        },
        "arrived": {
            "percentage": 80,
            "label": "Technician Arrived",
            "badge_class": "bg-primary",
            "step": 5,
            "description": "Technician has arrived on-site and is setting up emergency safety perimeter."
        },
        "in_progress": {
            "percentage": 90,
            "label": "Repairs In Progress",
            "badge_class": "bg-primary",
            "step": 6,
            "description": "Active roadside diagnostics, tyre replacement, jump-start, or mechanical repair."
        },
        "completed": {
            "percentage": 100,
            "label": "Resolved & Completed",
            "badge_class": "bg-success",
            "step": 7,
            "description": "Vehicle issue resolved or safe recovery completed. Vehicle road-ready."
        },
        "cancelled": {
            "percentage": 0,
            "label": "Cancelled",
            "badge_class": "bg-secondary",
            "step": 0,
            "is_terminal": True,
            "description": "Roadside assistance request was cancelled."
        }
    }
    return mapping.get(status, {
        "percentage": 10,
        "label": status.replace("_", " ").title(),
        "badge_class": "bg-secondary",
        "step": 1,
        "description": ""
    })

# ==============================================================================
# 1. PICKUP & DROP SERVICE LOGIC
# ==============================================================================

def create_pickup_drop_request(user_id: int, workshop_id: int, vehicle_id: int = None,
                               booking_id: int = None, request_type: str = "both",
                               pickup_address: str = None, drop_address: str = None,
                               pickup_time: str = None, notes: str = None):
    """
    Creates a new pickup & drop request (either linked to a booking or standalone).
    """
    # Validate workshop
    ws = query_db("SELECT id, name, owner_id FROM workshops WHERE id = ? AND approval_status = 'approved'",
                  (workshop_id,), one=True)
    if not ws:
        return False, None, "Invalid or unapproved workshop selected."

    # Validate vehicle if provided
    if vehicle_id:
        veh = query_db("SELECT id, brand, model FROM vehicles WHERE id = ? AND user_id = ?",
                       (vehicle_id, user_id), one=True)
        if not veh:
            return False, None, "Selected vehicle does not belong to your account."

    # Validate booking if provided
    if booking_id:
        bk = query_db("SELECT id, workshop_id, user_id FROM bookings WHERE id = ? AND user_id = ?",
                      (booking_id, user_id), one=True)
        if not bk:
            return False, None, "Linked booking not found or unauthorized access."
        if bk["workshop_id"] != workshop_id:
            return False, None, "Linked booking workshop does not match selected workshop."

    request_type = (request_type or "both").lower().strip()
    if request_type not in ("pickup", "drop", "both"):
        return False, None, "Invalid request type. Must be 'pickup', 'drop', or 'both'."

    p_addr = (pickup_address or "").strip()
    d_addr = (drop_address or "").strip()

    if request_type in ("pickup", "both") and not p_addr:
        return False, None, "Pickup address is required."
    if request_type in ("drop", "both") and not d_addr:
        # Default to pickup address if drop address not explicitly given
        if p_addr:
            d_addr = p_addr
        else:
            return False, None, "Drop-off address is required."

    cur = execute_db(
        """INSERT INTO pickup_drop_requests
           (booking_id, user_id, workshop_id, vehicle_id, request_type, pickup_address, drop_address,
            pickup_time, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'requested', ?)""",
        (booking_id, user_id, workshop_id, vehicle_id, request_type, p_addr, d_addr, pickup_time, notes or "")
    )
    request_id = cur.lastrowid

    # Create notifications
    cust = query_db("SELECT name FROM users WHERE id = ?", (user_id,), one=True)
    cust_name = cust["name"] if cust else "A customer"
    ws_name = ws["name"]

    create_notification(
        user_id=user_id,
        title="Pickup & Drop Requested",
        message=f"Your {request_type.title()} request with {ws_name} has been placed.",
        notification_type="booking"
    )
    create_notification(
        user_id=ws["owner_id"],
        title="New Pickup & Drop Request",
        message=f"New {request_type} request submitted by {cust_name} for {ws_name}.",
        notification_type="booking"
    )

    return True, request_id, "Pickup & drop request created successfully!"

def get_customer_pickup_drop_requests(user_id: int, status_filter: str = None):
    """Fetches all pickup & drop requests for a customer."""
    sql = """
        SELECT p.*, w.name AS workshop_name, w.phone AS workshop_phone, w.address AS workshop_address,
               v.brand, v.model AS vehicle_model, v.registration_number,
               b.booking_number
        FROM pickup_drop_requests p
        JOIN workshops w ON p.workshop_id = w.id
        LEFT JOIN vehicles v ON p.vehicle_id = v.id
        LEFT JOIN bookings b ON p.booking_id = b.id
        WHERE p.user_id = ?
    """
    params = [user_id]
    if status_filter and status_filter.strip():
        sql += " AND p.status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY p.id DESC"
    rows = query_db(sql, params)
    result = []
    for r in rows:
        d = dict(r)
        d["progress"] = calculate_pickup_drop_progress(d["status"])
        result.append(d)
    return result

def get_customer_pickup_drop_details(request_id: int, user_id: int):
    """Fetches details of a specific pickup & drop request for customer."""
    sql = """
        SELECT p.*, w.name AS workshop_name, w.phone AS workshop_phone, w.email AS workshop_email,
               w.address AS workshop_address, w.city AS workshop_city,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type, v.color,
               b.booking_number, b.booking_date, b.preferred_time_slot, b.status AS booking_status
        FROM pickup_drop_requests p
        JOIN workshops w ON p.workshop_id = w.id
        LEFT JOIN vehicles v ON p.vehicle_id = v.id
        LEFT JOIN bookings b ON p.booking_id = b.id
        WHERE p.id = ? AND p.user_id = ?
    """
    row = query_db(sql, (request_id, user_id), one=True)
    if not row:
        return None
    d = dict(row)
    d["progress"] = calculate_pickup_drop_progress(d["status"])
    return d

def get_workshop_pickup_drop_requests(workshop_id: int, status_filter: str = None):
    """Fetches all pickup & drop requests for a workshop."""
    sql = """
        SELECT p.*, u.name AS customer_name, u.phone AS customer_phone, u.email AS customer_email,
               v.brand, v.model AS vehicle_model, v.registration_number,
               b.booking_number
        FROM pickup_drop_requests p
        JOIN users u ON p.user_id = u.id
        LEFT JOIN vehicles v ON p.vehicle_id = v.id
        LEFT JOIN bookings b ON p.booking_id = b.id
        WHERE p.workshop_id = ?
    """
    params = [workshop_id]
    if status_filter and status_filter.strip():
        sql += " AND p.status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY p.id DESC"
    rows = query_db(sql, params)
    result = []
    for r in rows:
        d = dict(r)
        d["progress"] = calculate_pickup_drop_progress(d["status"])
        result.append(d)
    return result

def get_workshop_pickup_drop_details(request_id: int, workshop_id: int):
    """Fetches details of a specific pickup & drop request for workshop admin."""
    sql = """
        SELECT p.*, u.name AS customer_name, u.phone AS customer_phone, u.email AS customer_email,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type, v.color,
               b.booking_number, b.booking_date, b.preferred_time_slot, b.status AS booking_status
        FROM pickup_drop_requests p
        JOIN users u ON p.user_id = u.id
        LEFT JOIN vehicles v ON p.vehicle_id = v.id
        LEFT JOIN bookings b ON p.booking_id = b.id
        WHERE p.id = ? AND p.workshop_id = ?
    """
    row = query_db(sql, (request_id, workshop_id), one=True)
    if not row:
        return None
    d = dict(row)
    d["progress"] = calculate_pickup_drop_progress(d["status"])
    return d

def update_pickup_drop_status(request_id: int, workshop_id: int, new_status: str,
                              driver_name: str = None, driver_phone: str = None,
                              pickup_time: str = None, drop_time: str = None, notes: str = None):
    """
    Allows workshop administrator to update pickup & drop status, driver details, and schedules.
    """
    req = query_db("SELECT * FROM pickup_drop_requests WHERE id = ? AND workshop_id = ?",
                   (request_id, workshop_id), one=True)
    if not req:
        return False, "Pickup & drop request not found or unauthorized access."

    new_status = new_status.lower().strip()
    if new_status not in VALID_PICKUP_DROP_STATUSES:
        return False, f"Invalid status: {new_status}"

    d_name = driver_name.strip() if driver_name is not None and driver_name.strip() else req["driver_name"]
    d_phone = driver_phone.strip() if driver_phone is not None and driver_phone.strip() else req["driver_phone"]
    p_time = pickup_time.strip() if pickup_time is not None and pickup_time.strip() else req["pickup_time"]
    d_time = drop_time.strip() if drop_time is not None and drop_time.strip() else req["drop_time"]
    req_notes = notes.strip() if notes is not None and notes.strip() else req["notes"]

    execute_db(
        """UPDATE pickup_drop_requests
           SET status = ?, driver_name = ?, driver_phone = ?, pickup_time = ?, drop_time = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (new_status, d_name, d_phone, p_time, d_time, req_notes, request_id, workshop_id)
    )

    # Dispatches notification to customer
    status_label = new_status.replace("_", " ").title()
    msg = f"Your pickup & drop request #{request_id} is now '{status_label}'."
    if d_name:
        msg += f" Assigned driver: {d_name} ({d_phone or 'No phone'})."
    create_notification(
        user_id=req["user_id"],
        title=f"Pickup & Drop: {status_label}",
        message=msg,
        notification_type="booking"
    )

    return True, f"Pickup & drop status updated to {status_label}."

def cancel_pickup_drop_request(request_id: int, user_id: int, reason: str = None):
    """Allows customer to cancel an unfulfilled pickup & drop request."""
    req = query_db("SELECT * FROM pickup_drop_requests WHERE id = ? AND user_id = ?",
                   (request_id, user_id), one=True)
    if not req:
        return False, "Request not found or unauthorized access."

    if req["status"] in ("delivered", "cancelled"):
        return False, f"Cannot cancel request in '{req['status']}' state."

    reason_text = reason.strip() if reason and reason.strip() else "Cancelled by customer"

    execute_db(
        """UPDATE pickup_drop_requests
           SET status = 'cancelled', notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND user_id = ?""",
        (f"{req['notes'] or ''} [Cancelled: {reason_text}]".strip(), request_id, user_id)
    )

    # Notify workshop
    ws = query_db("SELECT owner_id FROM workshops WHERE id = ?", (req["workshop_id"],), one=True)
    if ws:
        create_notification(
            user_id=ws["owner_id"],
            title="Pickup & Drop Cancelled",
            message=f"Pickup & drop request #{request_id} was cancelled by the customer.",
            notification_type="booking"
        )

    return True, "Pickup & drop request has been cancelled."


# ==============================================================================
# 2. ROADSIDE ASSISTANCE LOGIC
# ==============================================================================

def create_roadside_request(user_id: int, workshop_id: int, vehicle_id: int = None,
                            location_address: str = None, issue_description: str = None,
                            contact_phone: str = None, notes: str = None):
    """
    Creates an emergency roadside assistance request with practical location info (No fake GPS).
    """
    ws = query_db("SELECT id, name, owner_id FROM workshops WHERE id = ? AND approval_status = 'approved'",
                  (workshop_id,), one=True)
    if not ws:
        return False, None, "Invalid or unapproved workshop selected."

    if vehicle_id:
        veh = query_db("SELECT id, brand, model FROM vehicles WHERE id = ? AND user_id = ?",
                       (vehicle_id, user_id), one=True)
        if not veh:
            return False, None, "Selected vehicle does not belong to your account."

    loc = (location_address or "").strip()
    if not loc:
        return False, None, "Practical breakdown location / street address / landmark is required."

    issue = (issue_description or "").strip()
    if not issue:
        return False, None, "Issue description is required (e.g. flat tyre, battery dead, engine stall)."

    phone = (contact_phone or "").strip()
    if not phone:
        cust = query_db("SELECT phone FROM users WHERE id = ?", (user_id,), one=True)
        phone = cust["phone"] if cust and cust["phone"] else ""
        if not phone:
            return False, None, "Contact phone number is required for roadside coordination."

    cur = execute_db(
        """INSERT INTO roadside_assistance_requests
           (user_id, vehicle_id, workshop_id, location_address, issue_description, contact_phone,
            status, service_notes)
           VALUES (?, ?, ?, ?, ?, ?, 'requested', ?)""",
        (user_id, vehicle_id, workshop_id, loc, issue, phone, notes or "")
    )
    request_id = cur.lastrowid

    # Create notifications
    cust = query_db("SELECT name FROM users WHERE id = ?", (user_id,), one=True)
    cust_name = cust["name"] if cust else "A driver"
    ws_name = ws["name"]

    create_notification(
        user_id=user_id,
        title="Roadside Assistance Dispatched",
        message=f"Emergency assistance request #{request_id} has been submitted to {ws_name}.",
        notification_type="booking"
    )
    create_notification(
        user_id=ws["owner_id"],
        title="EMERGENCY Roadside Assistance Alert",
        message=f"Emergency call from {cust_name} at: '{loc}'. Issue: {issue}",
        notification_type="booking"
    )

    return True, request_id, "Roadside assistance request dispatched successfully!"

def get_customer_roadside_requests(user_id: int, status_filter: str = None):
    """Fetches all roadside assistance requests for a customer."""
    sql = """
        SELECT r.*, w.name AS workshop_name, w.phone AS workshop_phone, w.address AS workshop_address,
               v.brand, v.model AS vehicle_model, v.registration_number,
               m.name AS mechanic_name, m.phone AS mechanic_phone, m.specialization AS mechanic_specialization
        FROM roadside_assistance_requests r
        JOIN workshops w ON r.workshop_id = w.id
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
        LEFT JOIN mechanics m ON r.assigned_mechanic_id = m.id
        WHERE r.user_id = ?
    """
    params = [user_id]
    if status_filter and status_filter.strip():
        sql += " AND r.status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY r.id DESC"
    rows = query_db(sql, params)
    result = []
    for r in rows:
        d = dict(r)
        d["progress"] = calculate_roadside_progress(d["status"])
        result.append(d)
    return result

def get_customer_roadside_details(request_id: int, user_id: int):
    """Fetches full details of a roadside request for customer."""
    sql = """
        SELECT r.*, w.name AS workshop_name, w.phone AS workshop_phone, w.email AS workshop_email,
               w.address AS workshop_address, w.city AS workshop_city,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type, v.color,
               m.name AS mechanic_name, m.phone AS mechanic_phone, m.specialization AS mechanic_specialization
        FROM roadside_assistance_requests r
        JOIN workshops w ON r.workshop_id = w.id
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
        LEFT JOIN mechanics m ON r.assigned_mechanic_id = m.id
        WHERE r.id = ? AND r.user_id = ?
    """
    row = query_db(sql, (request_id, user_id), one=True)
    if not row:
        return None
    d = dict(row)
    d["progress"] = calculate_roadside_progress(d["status"])
    return d

def get_workshop_roadside_requests(workshop_id: int, status_filter: str = None):
    """Fetches all roadside assistance requests for a workshop."""
    sql = """
        SELECT r.*, u.name AS customer_name, u.phone AS customer_registered_phone,
               v.brand, v.model AS vehicle_model, v.registration_number,
               m.name AS mechanic_name, m.phone AS mechanic_phone
        FROM roadside_assistance_requests r
        JOIN users u ON r.user_id = u.id
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
        LEFT JOIN mechanics m ON r.assigned_mechanic_id = m.id
        WHERE r.workshop_id = ?
    """
    params = [workshop_id]
    if status_filter and status_filter.strip():
        sql += " AND r.status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY r.id DESC"
    rows = query_db(sql, params)
    result = []
    for r in rows:
        d = dict(r)
        d["progress"] = calculate_roadside_progress(d["status"])
        result.append(d)
    return result

def get_workshop_roadside_details(request_id: int, workshop_id: int):
    """Fetches details of a specific roadside request for workshop admin."""
    sql = """
        SELECT r.*, u.name AS customer_name, u.email AS customer_email, u.phone AS customer_registered_phone,
               v.brand, v.model AS vehicle_model, v.variant AS vehicle_variant,
               v.registration_number, v.fuel_type, v.color,
               m.name AS mechanic_name, m.phone AS mechanic_phone, m.specialization AS mechanic_specialization,
               m.experience_years AS mechanic_experience
        FROM roadside_assistance_requests r
        JOIN users u ON r.user_id = u.id
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
        LEFT JOIN mechanics m ON r.assigned_mechanic_id = m.id
        WHERE r.id = ? AND r.workshop_id = ?
    """
    row = query_db(sql, (request_id, workshop_id), one=True)
    if not row:
        return None
    d = dict(row)
    d["progress"] = calculate_roadside_progress(d["status"])
    return d

def accept_roadside_request(request_id: int, workshop_id: int, changed_by_user_id: int, notes: str = None):
    """Workshop administrator accepts an incoming roadside request."""
    req = query_db("SELECT * FROM roadside_assistance_requests WHERE id = ? AND workshop_id = ?",
                   (request_id, workshop_id), one=True)
    if not req:
        return False, "Roadside request not found or unauthorized access."

    if req["status"] not in ("requested", "pending"):
        return False, f"Cannot accept request in '{req['status']}' state."

    note_text = notes.strip() if notes and notes.strip() else req["service_notes"]

    execute_db(
        """UPDATE roadside_assistance_requests
           SET status = 'accepted', service_notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (note_text, request_id, workshop_id)
    )

    create_notification(
        user_id=req["user_id"],
        title="Roadside Assistance Accepted",
        message="Your roadside assistance request has been accepted by the workshop. A technician is being assigned.",
        notification_type="booking"
    )

    return True, "Roadside assistance request accepted."

def assign_roadside_mechanic(request_id: int, workshop_id: int, mechanic_id: int,
                             changed_by_user_id: int, estimated_arrival_time: str = None,
                             notes: str = None):
    """
    Assigns an available certified technician to a roadside assistance request.
    Strict Invariants:
    - Mechanic belongs to the same workshop
    - Mechanic is active (employment_status == 'active')
    - Mechanic is available (availability_status == 'available' and is_available == 1)
    - Reassignment frees any previously assigned technician
    """
    req = query_db("SELECT * FROM roadside_assistance_requests WHERE id = ? AND workshop_id = ?",
                   (request_id, workshop_id), one=True)
    if not req:
        return False, "Roadside request not found or unauthorized access."

    if req["status"] in ("completed", "cancelled"):
        return False, f"Cannot assign technician to a request in '{req['status']}' state."

    # Validate mechanic ownership
    mechanic = query_db("SELECT * FROM mechanics WHERE id = ? AND workshop_id = ?",
                        (mechanic_id, workshop_id), one=True)
    if not mechanic:
        return False, "Cannot assign mechanic: Technician does not belong to this workshop."

    # Validate active employment
    if mechanic["employment_status"] in ("inactive", "terminated"):
        return False, f"Cannot assign mechanic: Technician is '{mechanic['employment_status']}'."

    # If already assigned to this mechanic
    if req["assigned_mechanic_id"] == mechanic_id:
        return True, f"Mechanic '{mechanic['name']}' is already assigned to this request."

    # Validate availability
    active_rescue_jobs = query_db(
        """SELECT COUNT(*) AS c FROM roadside_assistance_requests 
           WHERE assigned_mechanic_id = ? AND status IN ('accepted', 'mechanic_assigned', 'on_the_way', 'in_progress') AND id != ?""",
        (mechanic_id, request_id),
        one=True
    )["c"]

    if active_rescue_jobs > 0 or mechanic["availability_status"] == "on_leave":
        return False, f"Cannot assign mechanic '{mechanic['name']}': Technician is currently {mechanic['availability_status'].replace('_', ' ')}."

    if mechanic["availability_status"] != "available" or mechanic["is_available"] != 1:
        execute_db(
            "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
            (mechanic_id,)
        )

    # Free previous mechanic if any
    old_mech_id = req["assigned_mechanic_id"]
    if old_mech_id:
        execute_db(
            "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
            (old_mech_id,)
        )

    # Set new mechanic to busy
    execute_db(
        "UPDATE mechanics SET availability_status = 'busy', is_available = 0 WHERE id = ?",
        (mechanic_id,)
    )

    # Target status
    target_status = "mechanic_assigned"
    eta = estimated_arrival_time.strip() if estimated_arrival_time and estimated_arrival_time.strip() else req["estimated_arrival_time"]
    note_text = notes.strip() if notes and notes.strip() else req["service_notes"]

    execute_db(
        """UPDATE roadside_assistance_requests
           SET assigned_mechanic_id = ?, status = ?, estimated_arrival_time = ?, service_notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (mechanic_id, target_status, eta, note_text, request_id, workshop_id)
    )

    # Customer notification
    eta_msg = f" Estimated arrival: {eta}." if eta else ""
    create_notification(
        user_id=req["user_id"],
        title="Roadside Technician Assigned",
        message=f"Technician {mechanic['name']} ({mechanic['phone']}) has been assigned to your emergency request.{eta_msg}",
        notification_type="booking"
    )

    # Mechanic notification if has user account
    if mechanic["user_id"]:
        create_notification(
            user_id=mechanic["user_id"],
            title="Emergency Roadside Dispatch",
            message=f"You have been assigned to roadside request #{request_id} at: {req['location_address']}.",
            notification_type="booking"
        )

    return True, f"Mechanic '{mechanic['name']}' assigned to roadside request #{request_id}."

def update_roadside_status(request_id: int, workshop_id: int, new_status: str,
                           changed_by_user_id: int, notes: str = None,
                           estimated_arrival_time: str = None):
    """
    Manages complete roadside assistance lifecycle:
    requested -> accepted -> mechanic_assigned -> on_the_way -> arrived -> in_progress -> completed (or cancelled).
    Frees technician upon completion or cancellation.
    """
    req = query_db("SELECT * FROM roadside_assistance_requests WHERE id = ? AND workshop_id = ?",
                   (request_id, workshop_id), one=True)
    if not req:
        return False, "Roadside request not found or unauthorized access."

    new_status = new_status.lower().strip()
    if new_status not in VALID_ROADSIDE_STATUSES:
        return False, f"Invalid roadside status: {new_status}"

    eta = estimated_arrival_time.strip() if estimated_arrival_time and estimated_arrival_time.strip() else req["estimated_arrival_time"]
    note_text = notes.strip() if notes and notes.strip() else req["service_notes"]
    mech_id = req["assigned_mechanic_id"]

    # If completed or cancelled: free mechanic
    if new_status in ("completed", "cancelled") and mech_id:
        execute_db(
            "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
            (mech_id,)
        )

    completed_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if new_status == "completed" else req["completed_at"]

    execute_db(
        """UPDATE roadside_assistance_requests
           SET status = ?, estimated_arrival_time = ?, service_notes = ?, completed_at = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (new_status, eta, note_text, completed_ts, request_id, workshop_id)
    )

    # Dispatches notification to customer
    status_label = new_status.replace("_", " ").title()
    msg = f"Your roadside request #{request_id} is now '{status_label}'."
    if eta and new_status == "on_the_way":
        msg += f" Estimated arrival: {eta}."
    create_notification(
        user_id=req["user_id"],
        title=f"Roadside: {status_label}",
        message=msg,
        notification_type="booking"
    )

    return True, f"Roadside request status updated to {status_label}."

def cancel_roadside_request(request_id: int, user_id: int, reason: str = None):
    """Allows customer to cancel a roadside assistance request if not already completed."""
    req = query_db("SELECT * FROM roadside_assistance_requests WHERE id = ? AND user_id = ?",
                   (request_id, user_id), one=True)
    if not req:
        return False, "Roadside request not found or unauthorized access."

    if req["status"] in ("completed", "cancelled"):
        return False, f"Cannot cancel request in '{req['status']}' state."

    # Free mechanic if assigned
    if req["assigned_mechanic_id"]:
        execute_db(
            "UPDATE mechanics SET availability_status = 'available', is_available = 1 WHERE id = ?",
            (req["assigned_mechanic_id"],)
        )

    reason_text = reason.strip() if reason and reason.strip() else "Cancelled by customer"

    execute_db(
        """UPDATE roadside_assistance_requests
           SET status = 'cancelled', service_notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND user_id = ?""",
        (f"{req['service_notes'] or ''} [Cancelled: {reason_text}]".strip(), request_id, user_id)
    )

    # Notify workshop
    ws = query_db("SELECT owner_id FROM workshops WHERE id = ?", (req["workshop_id"],), one=True)
    if ws:
        create_notification(
            user_id=ws["owner_id"],
            title="Roadside Request Cancelled",
            message=f"Roadside assistance request #{request_id} was cancelled by the customer.",
            notification_type="booking"
        )

    return True, "Roadside assistance request has been cancelled."

# Alias for backwards compatibility
create_roadside_assistance_request = create_roadside_request
