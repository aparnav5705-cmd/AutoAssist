"""
Vehicle Management Service for AutoAssist.
Handles vehicle CRUD operations, ownership verification, registration validation,
and safe deletion constraints using parameterized SQL queries.
"""

import re
from datetime import datetime
from database import query_db, execute_db
from utils.vehicle_catalog import normalize_vehicle_type

REGISTRATION_REGEX = re.compile(r"^[A-Z0-9\s\-]{3,20}$", re.IGNORECASE)
ALLOWED_FUEL_TYPES = ["Petrol", "Diesel", "CNG", "Electric", "Hybrid", "LPG"]
ALLOWED_VEHICLE_CATEGORIES = ["Car", "Two-Wheeler"]

def validate_registration_number(reg_num: str):
    """
    Validate vehicle registration / license plate number.
    Returns (is_valid, normalized_string_or_error_message).
    """
    if not reg_num or not isinstance(reg_num, str):
        return False, "Registration number is required."
    normalized = reg_num.strip().upper()
    if not REGISTRATION_REGEX.match(normalized):
        return False, "Invalid registration number format. Must be 3-20 alphanumeric characters, hyphens or spaces."
    return True, normalized

def get_vehicles_by_user(user_id: int):
    """Fetch all vehicles belonging to a specific customer."""
    return query_db(
        """SELECT * FROM vehicles 
           WHERE user_id = ? 
           ORDER BY created_at DESC""",
        (user_id,)
    )

def get_vehicle_by_id(vehicle_id: int, user_id: int = None):
    """
    Fetch a single vehicle by ID.
    If user_id is provided, enforces customer ownership.
    Returns (vehicle_dict, error_message, status_code).
    """
    vehicle = query_db("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,), one=True)
    if not vehicle:
        return None, "Vehicle not found.", 404

    if user_id is not None and vehicle["user_id"] != user_id:
        return None, "You do not have permission to access this vehicle.", 403

    return dict(vehicle), None, 200

def add_vehicle(user_id: int, brand: str, model: str, variant: str,
                manufacturing_year: int, fuel_type: str, color: str,
                odometer: int, registration_number: str, vin: str = None,
                vehicle_type: str = None):
    """
    Registers a new vehicle (Car or Two-Wheeler) for a customer.
    Validates required fields, fuel types, year ranges, and unique registration numbers.
    """
    # 1. Validate Brand and Model
    if not brand or not brand.strip():
        return False, None, "Vehicle brand/make is required."
    brand = brand.strip()

    if not model or not model.strip():
        return False, None, "Vehicle model is required."
    model = model.strip()

    variant = variant.strip() if variant else ""
    color = color.strip() if color else "Unspecified"
    vin = vin.strip() if vin else None
    normalized_vtype = normalize_vehicle_type(vehicle_type, brand, model)

    # 2. Validate Year
    try:
        manufacturing_year = int(manufacturing_year)
    except (ValueError, TypeError):
        return False, None, "Manufacturing year must be a valid number."

    current_year = datetime.now().year
    if manufacturing_year < 1970 or manufacturing_year > current_year + 1:
        return False, None, f"Manufacturing year must be between 1970 and {current_year + 1}."

    # 3. Validate Fuel Type
    if fuel_type not in ALLOWED_FUEL_TYPES:
        return False, None, f"Invalid fuel type. Allowed: {', '.join(ALLOWED_FUEL_TYPES)}."

    # 4. Validate Odometer
    try:
        odometer = int(odometer)
    except (ValueError, TypeError):
        return False, None, "Odometer reading must be a valid number."

    if odometer < 0:
        return False, None, "Odometer reading cannot be negative."

    # 5. Validate Registration Number
    is_valid_reg, reg_or_err = validate_registration_number(registration_number)
    if not is_valid_reg:
        return False, None, reg_or_err
    reg_num = reg_or_err

    # 6. Check Uniqueness of Registration Number
    existing = query_db("SELECT id FROM vehicles WHERE registration_number = ?", (reg_num,), one=True)
    if existing:
        return False, None, f"A vehicle with registration number '{reg_num}' is already registered."

    # 7. Insert Vehicle with Parameterized SQL (saving both brand/make and manufacturing_year/year)
    cur = execute_db(
        """INSERT INTO vehicles 
           (user_id, vehicle_type, brand, make, model, variant, manufacturing_year, year, registration_number, fuel_type, color, odometer, mileage_km, vin)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, normalized_vtype, brand, brand, model, variant, manufacturing_year, manufacturing_year, reg_num, fuel_type, color, odometer, odometer, vin)
    )

    return True, cur.lastrowid, "Vehicle registered successfully!"

def update_vehicle(vehicle_id: int, user_id: int, brand: str, model: str, variant: str,
                   manufacturing_year: int, fuel_type: str, color: str,
                   odometer: int, registration_number: str, vin: str = None,
                   vehicle_type: str = None):
    """
    Updates an existing vehicle owned by user_id.
    """
    # Verify ownership
    vehicle, err_msg, status_code = get_vehicle_by_id(vehicle_id, user_id)
    if not vehicle:
        return False, err_msg

    if not brand or not brand.strip():
        return False, "Vehicle brand/make is required."
    brand = brand.strip()

    if not model or not model.strip():
        return False, "Vehicle model is required."
    model = model.strip()

    variant = variant.strip() if variant else ""
    color = color.strip() if color else "Unspecified"
    vin = vin.strip() if vin else None
    normalized_vtype = normalize_vehicle_type(
        vehicle_type if vehicle_type is not None else vehicle.get("vehicle_type"),
        brand,
        model,
    )

    try:
        manufacturing_year = int(manufacturing_year)
    except (ValueError, TypeError):
        return False, "Manufacturing year must be a valid number."

    current_year = datetime.now().year
    if manufacturing_year < 1970 or manufacturing_year > current_year + 1:
        return False, f"Manufacturing year must be between 1970 and {current_year + 1}."

    if fuel_type not in ALLOWED_FUEL_TYPES:
        return False, f"Invalid fuel type. Allowed: {', '.join(ALLOWED_FUEL_TYPES)}."

    try:
        odometer = int(odometer)
    except (ValueError, TypeError):
        return False, "Odometer reading must be a valid number."

    if odometer < 0:
        return False, "Odometer reading cannot be negative."

    is_valid_reg, reg_or_err = validate_registration_number(registration_number)
    if not is_valid_reg:
        return False, reg_or_err
    reg_num = reg_or_err

    # Check uniqueness excluding current vehicle
    existing = query_db(
        "SELECT id FROM vehicles WHERE registration_number = ? AND id != ?",
        (reg_num, vehicle_id),
        one=True
    )
    if existing:
        return False, f"Another vehicle with registration number '{reg_num}' already exists."

    execute_db(
        """UPDATE vehicles 
           SET vehicle_type = ?, brand = ?, make = ?, model = ?, variant = ?, manufacturing_year = ?, year = ?,
               registration_number = ?, fuel_type = ?, color = ?, odometer = ?, mileage_km = ?,
               vin = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND user_id = ?""",
        (normalized_vtype, brand, brand, model, variant, manufacturing_year, manufacturing_year, reg_num, fuel_type, color, odometer, odometer, vin, vehicle_id, user_id)
    )

    return True, "Vehicle details updated successfully."

def delete_vehicle(vehicle_id: int, user_id: int):
    """
    Deletes a vehicle owned by user_id if deletion is allowed.
    Checks for active bookings or service history.
    """
    vehicle, err_msg, status_code = get_vehicle_by_id(vehicle_id, user_id)
    if not vehicle:
        return False, err_msg

    # 1. Check if vehicle has active bookings
    active_bookings = query_db(
        """SELECT COUNT(*) AS count FROM bookings 
           WHERE vehicle_id = ? AND status IN ('pending', 'confirmed', 'in_progress', 'ready_for_delivery')""",
        (vehicle_id,),
        one=True
    )
    if active_bookings and active_bookings["count"] > 0:
        return False, f"Cannot delete vehicle with active or in-progress bookings ({active_bookings['count']} active)."

    # 2. Check if vehicle has past completed bookings or service history (relational integrity check)
    past_bookings = query_db(
        "SELECT COUNT(*) AS count FROM bookings WHERE vehicle_id = ?",
        (vehicle_id,),
        one=True
    )
    if past_bookings and past_bookings["count"] > 0:
        return False, "Cannot delete vehicle because it is linked to historical service bookings. Deletion is restricted to preserve service audit trails."

    execute_db("DELETE FROM vehicles WHERE id = ? AND user_id = ?", (vehicle_id, user_id))
    return True, f"Vehicle '{vehicle['registration_number']}' has been removed from your garage."
