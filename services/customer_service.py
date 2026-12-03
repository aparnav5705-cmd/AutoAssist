"""
Customer Profile and Dashboard Service for AutoAssist.
Handles customer profile management, password updates, and dashboard aggregations.
"""

from werkzeug.security import check_password_hash, generate_password_hash
from database import query_db, execute_db
from utils.validators import validate_email_format, validate_phone_format, validate_password_strength

def get_customer_profile(user_id: int):
    """Fetch complete customer user record."""
    user = query_db("SELECT * FROM users WHERE id = ? AND role = 'customer'", (user_id,), one=True)
    return dict(user) if user else None

def update_customer_profile(user_id: int, name: str, email: str, phone: str):
    """
    Updates customer profile details.
    Validates name, email, phone, and ensures uniqueness.
    """
    if not name or not name.strip():
        return False, "Full name cannot be blank."
    name = name.strip()

    valid_email, email_or_err = validate_email_format(email)
    if not valid_email:
        return False, email_or_err
    email = email_or_err

    valid_phone, phone_or_err = validate_phone_format(phone)
    if not valid_phone:
        return False, phone_or_err
    phone = phone_or_err

    # Check email uniqueness (excluding current user)
    existing_email = query_db(
        "SELECT id FROM users WHERE email = ? AND id != ?",
        (email, user_id),
        one=True
    )
    if existing_email:
        return False, "This email address is already registered to another account."

    # Check phone uniqueness (excluding current user)
    existing_phone = query_db(
        "SELECT id FROM users WHERE phone = ? AND id != ?",
        (phone, user_id),
        one=True
    )
    if existing_phone:
        return False, "This phone number is already registered to another account."

    execute_db(
        """UPDATE users 
           SET name = ?, email = ?, phone = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (name, email, phone, user_id)
    )

    return True, "Profile updated successfully."

def change_customer_password(user_id: int, current_password: str, new_password: str, confirm_password: str):
    """
    Validates current password and updates with new hashed password.
    """
    user = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
    if not user:
        return False, "User not found."

    if not current_password:
        return False, "Current password is required."

    if not check_password_hash(user["password_hash"], current_password):
        return False, "Current password entered is incorrect."

    if not new_password:
        return False, "New password is required."

    if new_password != confirm_password:
        return False, "New passwords do not match."

    if check_password_hash(user["password_hash"], new_password):
        return False, "New password cannot be identical to your current password."

    valid_pw, pw_err = validate_password_strength(new_password)
    if not valid_pw:
        return False, pw_err

    new_hash = generate_password_hash(new_password)
    execute_db(
        "UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (new_hash, user_id)
    )

    return True, "Your password has been changed successfully."

def get_customer_dashboard_metrics(user_id: int):
    """Fetches high-level metrics and recent records for customer dashboard."""
    vehicles = query_db("SELECT * FROM vehicles WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    
    bookings = query_db(
        """SELECT b.*, w.name AS workshop_name, v.brand, v.model AS vehicle_model, v.registration_number
           FROM bookings b
           JOIN workshops w ON b.workshop_id = w.id
           JOIN vehicles v ON b.vehicle_id = v.id
           WHERE b.user_id = ?
           ORDER BY b.created_at DESC""",
        (user_id,)
    )

    active_bookings_count = sum(
        1 for b in bookings if b["status"] in ("pending", "confirmed", "in_progress", "ready_for_delivery")
    )
    completed_bookings_count = sum(
        1 for b in bookings if b["status"] == "completed"
    )

    notifications = query_db(
        """SELECT * FROM notifications 
           WHERE user_id = ? 
           ORDER BY created_at DESC LIMIT 5""",
        (user_id,)
    )

    return {
        "vehicles": [dict(v) for v in vehicles],
        "bookings": [dict(b) for b in bookings],
        "active_bookings_count": active_bookings_count,
        "completed_bookings_count": completed_bookings_count,
        "total_vehicles_count": len(vehicles),
        "notifications": [dict(n) for n in notifications]
    }
