"""
Workshop, Mechanic and Service Management Service for AutoAssist.
Handles Workshop profile, Mechanic CRUD with strict workshop isolation,
Service Categories, and Workshop Services CRUD with search and filtering.
"""

from database import query_db, execute_db
from utils.validators import validate_email_format, validate_phone_format

def get_workshop_by_owner(owner_id: int):
    """Fetch the workshop owned by a specific workshop administrator."""
    workshop = query_db("SELECT * FROM workshops WHERE owner_id = ?", (owner_id,), one=True)
    return dict(workshop) if workshop else None

def get_workshop_by_id(workshop_id: int):
    """Fetch workshop by its ID."""
    workshop = query_db("SELECT * FROM workshops WHERE id = ?", (workshop_id,), one=True)
    return dict(workshop) if workshop else None

def get_all_workshops():
    """Fetch all workshops on platform for admin filtering."""
    rows = query_db("SELECT * FROM workshops ORDER BY name ASC")
    return [dict(r) for r in rows]

def update_workshop_profile(workshop_id: int, owner_id: int, name: str, description: str,
                            phone: str, email: str, address: str, city: str, state: str,
                            pincode: str, opening_time: str, closing_time: str):
    """
    Updates workshop details with ownership validation.
    """
    workshop = query_db("SELECT * FROM workshops WHERE id = ? AND owner_id = ?", (workshop_id, owner_id), one=True)
    if not workshop:
        return False, "Workshop not found or unauthorized access."

    if not name or not name.strip():
        return False, "Workshop name cannot be blank."
    name = name.strip()

    valid_email, email_or_err = validate_email_format(email)
    if not valid_email:
        return False, email_or_err
    email = email_or_err

    valid_phone, phone_or_err = validate_phone_format(phone)
    if not valid_phone:
        return False, phone_or_err
    phone = phone_or_err

    if not address or not address.strip():
        return False, "Address is required."
    address = address.strip()

    city = city.strip() if city else "City"
    state = state.strip() if state else "State"
    pincode = pincode.strip() if pincode else ""
    opening_time = opening_time.strip() if opening_time else "09:00 AM"
    closing_time = closing_time.strip() if closing_time else "07:00 PM"
    description = description.strip() if description else ""

    execute_db(
        """UPDATE workshops 
           SET name = ?, description = ?, address = ?, city = ?, state = ?,
               pincode = ?, postal_code = ?, phone = ?, email = ?,
               opening_time = ?, closing_time = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND owner_id = ?""",
        (name, description, address, city, state, pincode, pincode, phone, email, opening_time, closing_time, workshop_id, owner_id)
    )

    return True, "Workshop details updated successfully."

def get_workshop_dashboard_metrics(workshop_id: int):
    """Returns aggregated performance metrics for the workshop dashboard."""
    mechanics_count = query_db(
        "SELECT COUNT(*) AS c FROM mechanics WHERE workshop_id = ? AND employment_status NOT IN ('inactive', 'terminated')",
        (workshop_id,), one=True
    )["c"]

    services_count = query_db(
        "SELECT COUNT(*) AS c FROM services WHERE workshop_id = ? AND (active = 1 OR is_active = 1)",
        (workshop_id,), one=True
    )["c"]

    total_orders = query_db(
        "SELECT COUNT(*) AS c FROM bookings WHERE workshop_id = ?",
        (workshop_id,), one=True
    )["c"]

    active_orders = query_db(
        """SELECT COUNT(*) AS c FROM bookings 
           WHERE workshop_id = ? AND status IN ('pending', 'confirmed', 'in_progress', 'ready_for_delivery')""",
        (workshop_id,), one=True
    )["c"]

    completed_orders = query_db(
        "SELECT COUNT(*) AS c FROM bookings WHERE workshop_id = ? AND status = 'completed'",
        (workshop_id,), one=True
    )["c"]

    # Average rating from feedback
    avg_rating_row = query_db(
        "SELECT AVG(rating) AS avg_r, COUNT(*) AS count FROM feedback WHERE workshop_id = ?",
        (workshop_id,), one=True
    )
    avg_rating = round(avg_rating_row["avg_r"], 1) if avg_rating_row and avg_rating_row["avg_r"] else 5.0
    review_count = avg_rating_row["count"] if avg_rating_row else 0

    return {
        "mechanics_count": mechanics_count,
        "services_count": services_count,
        "total_orders": total_orders,
        "active_orders": active_orders,
        "completed_orders": completed_orders,
        "avg_rating": avg_rating,
        "review_count": review_count
    }

# --- MECHANIC MANAGEMENT (STRICT WORKSHOP ISOLATION) ---

def get_mechanics_by_workshop(workshop_id: int, search_query: str = None,
                              employment_status: str = None, availability_status: str = None):
    """
    Search and filter mechanics strictly belonging to workshop_id.
    """
    sql = "SELECT * FROM mechanics WHERE workshop_id = ?"
    params = [workshop_id]

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (name LIKE ? OR specialization LIKE ? OR email LIKE ? OR phone LIKE ?)"
        params.extend([term, term, term, term])

    if employment_status and employment_status.strip():
        sql += " AND employment_status = ?"
        params.append(employment_status.strip())

    if availability_status and availability_status.strip():
        sql += " AND availability_status = ?"
        params.append(availability_status.strip())

    sql += " ORDER BY id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_mechanic_by_id(mechanic_id: int, workshop_id: int):
    """
    Fetches a mechanic ensuring strict workshop ownership.
    """
    row = query_db(
        "SELECT * FROM mechanics WHERE id = ? AND workshop_id = ?",
        (mechanic_id, workshop_id),
        one=True
    )
    return dict(row) if row else None

def add_mechanic(workshop_id: int, name: str, email: str, phone: str,
                 specialization: str, experience_years: int,
                 availability_status: str = "available",
                 employment_status: str = "active"):
    """
    Registers a new mechanic under workshop_id.
    """
    if not name or not name.strip():
        return False, None, "Mechanic name is required."
    name = name.strip()

    valid_email, email_or_err = validate_email_format(email)
    if not valid_email:
        return False, None, email_or_err
    email = email_or_err

    valid_phone, phone_or_err = validate_phone_format(phone)
    if not valid_phone:
        return False, None, phone_or_err
    phone = phone_or_err

    if not specialization or not specialization.strip():
        return False, None, "Specialization is required."
    specialization = specialization.strip()

    try:
        experience_years = int(experience_years)
    except (ValueError, TypeError):
        return False, None, "Experience must be a valid number of years."

    if experience_years < 0:
        return False, None, "Experience cannot be negative."

    if availability_status not in ("available", "busy", "on_leave"):
        availability_status = "available"

    if employment_status not in ("senior", "junior", "active", "inactive", "terminated"):
        employment_status = "senior"

    is_available = 1 if availability_status == "available" and employment_status not in ("inactive", "terminated") else 0

    cur = execute_db(
        """INSERT INTO mechanics 
           (workshop_id, name, email, phone, specialization, experience_years, availability_status, employment_status, is_available)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (workshop_id, name, email, phone, specialization, experience_years, availability_status, employment_status, is_available)
    )

    return True, cur.lastrowid, "Mechanic registered successfully!"

def update_mechanic(mechanic_id: int, workshop_id: int, name: str, email: str, phone: str,
                    specialization: str, experience_years: int,
                    availability_status: str, employment_status: str):
    """
    Updates mechanic details under workshop_id.
    """
    mechanic = get_mechanic_by_id(mechanic_id, workshop_id)
    if not mechanic:
        return False, "Mechanic not found or unauthorized access."

    if not name or not name.strip():
        return False, "Mechanic name is required."
    name = name.strip()

    valid_email, email_or_err = validate_email_format(email)
    if not valid_email:
        return False, email_or_err
    email = email_or_err

    valid_phone, phone_or_err = validate_phone_format(phone)
    if not valid_phone:
        return False, phone_or_err
    phone = phone_or_err

    if not specialization or not specialization.strip():
        return False, "Specialization is required."
    specialization = specialization.strip()

    try:
        experience_years = int(experience_years)
    except (ValueError, TypeError):
        return False, "Experience must be a valid number of years."

    if experience_years < 0:
        return False, "Experience cannot be negative."

    if availability_status not in ("available", "busy", "on_leave"):
        availability_status = "available"

    if employment_status not in ("senior", "junior", "active", "inactive", "terminated"):
        employment_status = "senior"

    is_available = 1 if availability_status == "available" and employment_status not in ("inactive", "terminated") else 0

    execute_db(
        """UPDATE mechanics 
           SET name = ?, email = ?, phone = ?, specialization = ?,
               experience_years = ?, availability_status = ?, employment_status = ?, is_available = ?
           WHERE id = ? AND workshop_id = ?""",
        (name, email, phone, specialization, experience_years, availability_status, employment_status, is_available, mechanic_id, workshop_id)
    )

    return True, "Mechanic information updated successfully."

def toggle_mechanic_status(mechanic_id: int, workshop_id: int):
    """
    Deactivates or toggles mechanic employment status between active and inactive.
    """
    mechanic = get_mechanic_by_id(mechanic_id, workshop_id)
    if not mechanic:
        return False, "Mechanic not found or unauthorized access."

    # Check if currently active (including 'senior', 'junior', 'active')
    is_curr_active = (mechanic["employment_status"] not in ("inactive", "terminated")) and (mechanic.get("availability_status") != "on_leave")
    new_status = "inactive" if is_curr_active else "active"
    new_avail = "on_leave" if is_curr_active else "available"
    new_is_avail = 0 if is_curr_active else 1

    execute_db(
        """UPDATE mechanics 
           SET employment_status = ?, availability_status = ?, is_available = ?
           WHERE id = ? AND workshop_id = ?""",
        (new_status, new_avail, new_is_avail, mechanic_id, workshop_id)
    )

    action_label = "deactivated" if new_status == "inactive" else "activated"
    return True, f"Mechanic '{mechanic['name']}' has been {action_label}."

# --- SERVICE CATEGORIES ---

def get_all_categories(active_only: bool = False):
    """Fetch service categories."""
    sql = "SELECT * FROM service_categories"
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY name ASC"
    return [dict(r) for r in query_db(sql)]

def add_service_category(name: str, description: str = None, icon: str = "wrench"):
    """Creates a new service category."""
    if not name or not name.strip():
        return False, None, "Category name is required."
    name = name.strip()

    existing = query_db("SELECT id FROM service_categories WHERE name = ?", (name,), one=True)
    if existing:
        return False, None, f"Category '{name}' already exists."

    cur = execute_db(
        "INSERT INTO service_categories (name, description, icon, is_active) VALUES (?, ?, ?, 1)",
        (name, description or "", icon or "wrench")
    )
    return True, cur.lastrowid, "Service category created successfully."

# --- SERVICES MANAGEMENT (STRICT WORKSHOP ISOLATION) ---

ALLOWED_SERVICE_VEHICLE_TYPES = ("Car", "Two-Wheeler", "Both")


def _normalize_service_vehicle_type(value: str) -> str:
    if not value:
        return "Both"
    v = value.strip().lower()
    if v in ("car", "cars"):
        return "Car"
    if v in ("two-wheeler", "two-wheelers", "two wheeler", "bike", "scooter"):
        return "Two-Wheeler"
    return "Both"


def get_services_by_workshop(workshop_id: int, search_query: str = None,
                             category_id: int = None, active_filter: str = None,
                             vehicle_type: str = None):
    """
    Returns services offered by workshop_id, joined with categories, supporting search & filtering.
    """
    sql = """SELECT s.*, c.name AS category_name, c.icon AS category_icon
             FROM services s
             JOIN service_categories c ON s.category_id = c.id
             WHERE s.workshop_id = ?"""
    params = [workshop_id]

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (s.name LIKE ? OR s.description LIKE ?)"
        params.extend([term, term])

    if category_id:
        sql += " AND s.category_id = ?"
        params.append(category_id)

    if vehicle_type and vehicle_type.strip() in ALLOWED_SERVICE_VEHICLE_TYPES:
        vt = vehicle_type.strip()
        if vt in ("Car", "Two-Wheeler"):
            sql += " AND (s.vehicle_type = ? OR s.vehicle_type = 'Both')"
            params.append(vt)
        else:
            sql += " AND s.vehicle_type = ?"
            params.append(vt)

    if active_filter is not None and active_filter != "":
        val = 1 if active_filter in ("1", "true", "active") else 0
        sql += " AND (s.active = ? OR s.is_active = ?)"
        params.extend([val, val])

    sql += " ORDER BY s.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_service_by_id(service_id: int, workshop_id: int = None):
    """Fetches a service by ID, optionally verifying workshop ownership."""
    sql = """SELECT s.*, c.name AS category_name, c.icon AS category_icon
             FROM services s
             JOIN service_categories c ON s.category_id = c.id
             WHERE s.id = ?"""
    params = [service_id]
    if workshop_id is not None:
        sql += " AND s.workshop_id = ?"
        params.append(workshop_id)

    row = query_db(sql, params, one=True)
    return dict(row) if row else None

def add_service(workshop_id: int, category_id: int, name: str, description: str,
                price: float, estimated_duration: int, active: int = 1,
                vehicle_type: str = "Both"):
    """
    Adds a new service item for a workshop.
    """
    if not name or not name.strip():
        return False, None, "Service name is required."
    name = name.strip()

    try:
        category_id = int(category_id)
    except (ValueError, TypeError):
        return False, None, "Valid category selection is required."

    cat = query_db("SELECT id FROM service_categories WHERE id = ?", (category_id,), one=True)
    if not cat:
        return False, None, "Selected service category does not exist."

    try:
        price = float(price)
    except (ValueError, TypeError):
        return False, None, "Price must be a valid number."

    if price < 0:
        return False, None, "Service price cannot be negative."

    try:
        estimated_duration = int(estimated_duration)
    except (ValueError, TypeError):
        return False, None, "Estimated duration must be a valid number of minutes."

    if estimated_duration <= 0:
        return False, None, "Estimated duration must be greater than zero."

    active_val = 1 if active in (1, "1", True, "true") else 0
    vtype_val = _normalize_service_vehicle_type(vehicle_type)

    cur = execute_db(
        """INSERT INTO services 
           (workshop_id, category_id, vehicle_type, name, description, price, base_price, estimated_duration, estimated_duration_minutes, active, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (workshop_id, category_id, vtype_val, name, description or "", price, price, estimated_duration, estimated_duration, active_val, active_val)
    )

    return True, cur.lastrowid, "Service package registered successfully!"

def update_service(service_id: int, workshop_id: int, category_id: int, name: str,
                   description: str, price: float, estimated_duration: int, active: int = 1,
                   vehicle_type: str = None):
    """
    Updates an existing service owned by workshop_id.
    """
    service = get_service_by_id(service_id, workshop_id)
    if not service:
        return False, "Service package not found or unauthorized access."

    if not name or not name.strip():
        return False, "Service name is required."
    name = name.strip()

    try:
        category_id = int(category_id)
    except (ValueError, TypeError):
        return False, "Valid category selection is required."

    cat = query_db("SELECT id FROM service_categories WHERE id = ?", (category_id,), one=True)
    if not cat:
        return False, "Selected service category does not exist."

    try:
        price = float(price)
    except (ValueError, TypeError):
        return False, "Price must be a valid number."

    if price < 0:
        return False, "Service price cannot be negative."

    try:
        estimated_duration = int(estimated_duration)
    except (ValueError, TypeError):
        return False, "Estimated duration must be a valid number of minutes."

    if estimated_duration <= 0:
        return False, "Estimated duration must be greater than zero."

    active_val = 1 if active in (1, "1", True, "true") else 0
    vtype_val = _normalize_service_vehicle_type(
        vehicle_type if vehicle_type is not None else service.get("vehicle_type")
    )

    execute_db(
        """UPDATE services 
           SET category_id = ?, vehicle_type = ?, name = ?, description = ?, price = ?, base_price = ?,
               estimated_duration = ?, estimated_duration_minutes = ?, active = ?, is_active = ?,
               updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (category_id, vtype_val, name, description or "", price, price, estimated_duration, estimated_duration, active_val, active_val, service_id, workshop_id)
    )

    return True, "Service package updated successfully."

def toggle_service_status(service_id: int, workshop_id: int):
    """
    Toggles the active state of a service package.
    """
    service = get_service_by_id(service_id, workshop_id)
    if not service:
        return False, "Service package not found or unauthorized access."

    current_val = service.get("active", service.get("is_active", 1))
    new_val = 0 if current_val == 1 else 1

    execute_db(
        """UPDATE services 
           SET active = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND workshop_id = ?""",
        (new_val, new_val, service_id, workshop_id)
    )

    action_label = "deactivated" if new_val == 0 else "activated"
    return True, f"Service '{service['name']}' has been {action_label}."
