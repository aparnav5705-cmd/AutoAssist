"""
Customer Feedback and Rating Service for AutoAssist.
Enforces that feedback is allowed ONLY for completed services.
Validates ratings strictly between 1 and 5.
Maintains data isolation:
- Workshop administrator can only view feedback related to their workshop.
- Admin can view all platform feedback.
"""

from datetime import datetime
from database import query_db, execute_db
from services.booking_service import create_notification

def get_unread_notification_count(user_id: int) -> int:
    """Returns the total number of unread notifications for a user."""
    row = query_db(
        "SELECT COUNT(*) AS c FROM notifications WHERE user_id = ? AND is_read = 0",
        (user_id,),
        one=True
    )
    return row["c"] if row else 0

def submit_feedback(user_id: int, booking_id: int, rating: int, comments: str = None):
    """
    Submits customer rating and review for a service booking.
    Strict Invariants:
    1. Booking must exist and belong to user_id.
    2. Feedback is allowed ONLY for completed services (status == 'completed').
    3. Rating must be an integer between 1 and 5.
    4. Only ONE feedback submission allowed per booking (enforced by DB UNIQUE constraint & check).
    """
    # 1. Fetch booking
    booking = query_db(
        "SELECT * FROM bookings WHERE id = ?",
        (booking_id,),
        one=True
    )
    if not booking:
        return False, None, "Booking record not found."

    # 2. Ownership check
    if booking["user_id"] != user_id:
        return False, None, "Security Error: You can only review bookings placed from your account."

    # 3. Completion check
    if booking["status"] != "completed":
        return False, None, f"Feedback is allowed only for completed services. Current booking status is '{booking['status'].title()}'."

    # 4. Rating validation
    try:
        rating_val = int(rating)
        if rating_val < 1 or rating_val > 5:
            return False, None, "Rating must be between 1 and 5 stars."
    except (ValueError, TypeError):
        return False, None, "Invalid rating value. Must be an integer between 1 and 5."

    # 5. Check duplicate feedback
    existing = query_db(
        "SELECT id FROM feedback WHERE booking_id = ?",
        (booking_id,),
        one=True
    )
    if existing:
        return False, None, "Feedback has already been submitted for this service booking."

    clean_comments = comments.strip() if comments and comments.strip() else None

    # 6. Insert feedback record
    cur = execute_db(
        """INSERT INTO feedback (booking_id, user_id, workshop_id, rating, comments)
           VALUES (?, ?, ?, ?, ?)""",
        (booking_id, user_id, booking["workshop_id"], rating_val, clean_comments)
    )
    feedback_id = cur.lastrowid

    # 7. Notify workshop owner
    ws = query_db("SELECT name, owner_id FROM workshops WHERE id = ?", (booking["workshop_id"],), one=True)
    if ws and ws["owner_id"]:
        cust = query_db("SELECT name FROM users WHERE id = ?", (user_id,), one=True)
        cust_name = cust["name"] if cust else "A customer"
        create_notification(
            user_id=ws["owner_id"],
            title="New Customer Review",
            message=f"{cust_name} gave a {rating_val}-star review for Booking #{booking['booking_number']}.",
            notification_type="info"
        )

    return True, feedback_id, "Thank you! Your feedback has been submitted successfully."

def get_feedback_by_booking(booking_id: int):
    """Retrieves feedback associated with a specific booking."""
    sql = """
        SELECT f.*, u.name AS customer_name, u.email AS customer_email,
               w.name AS workshop_name
        FROM feedback f
        JOIN users u ON f.user_id = u.id
        JOIN workshops w ON f.workshop_id = w.id
        WHERE f.booking_id = ?
    """
    row = query_db(sql, (booking_id,), one=True)
    return dict(row) if row else None

def get_customer_feedback(user_id: int):
    """Retrieves all feedback submitted by a specific customer."""
    sql = """
        SELECT f.*, b.booking_number, b.booking_date,
               w.name AS workshop_name, w.city AS workshop_city,
               v.brand, v.model AS vehicle_model, v.registration_number
        FROM feedback f
        JOIN bookings b ON f.booking_id = b.id
        JOIN workshops w ON f.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE f.user_id = ?
        ORDER BY f.created_at DESC
    """
    rows = query_db(sql, (user_id,))
    return [dict(r) for r in rows]

def get_workshop_feedback(workshop_id: int, min_rating: int = None):
    """
    Retrieves all feedback for a specific workshop.
    Workshop administrators can only access reviews belonging to their workshop.
    """
    sql = """
        SELECT f.*, b.booking_number, b.booking_date,
               u.name AS customer_name, u.email AS customer_email,
               v.brand, v.model AS vehicle_model, v.registration_number
        FROM feedback f
        JOIN bookings b ON f.booking_id = b.id
        JOIN users u ON f.user_id = u.id
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE f.workshop_id = ?
    """
    params = [workshop_id]
    if min_rating:
        sql += " AND f.rating >= ?"
        params.append(int(min_rating))

    sql += " ORDER BY f.created_at DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_workshop_feedback_summary(workshop_id: int) -> dict:
    """Calculates rating distribution and metrics for a specific workshop."""
    total_row = query_db(
        """SELECT COUNT(*) AS total_reviews, COALESCE(AVG(rating), 0.0) AS avg_rating 
           FROM feedback WHERE workshop_id = ?""",
        (workshop_id,),
        one=True
    )
    total_reviews = total_row["total_reviews"] if total_row else 0
    avg_rating = round(total_row["avg_rating"], 1) if total_row and total_row["avg_rating"] else 0.0

    stars_distribution = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
    stars_percentage = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}

    dist_rows = query_db(
        "SELECT rating, COUNT(*) AS c FROM feedback WHERE workshop_id = ? GROUP BY rating",
        (workshop_id,)
    )
    for r in dist_rows:
        rt = r["rating"]
        c = r["c"]
        if rt in stars_distribution:
            stars_distribution[rt] = c
            if total_reviews > 0:
                stars_percentage[rt] = round((c / total_reviews) * 100)

    return {
        "total_reviews": total_reviews,
        "avg_rating": avg_rating,
        "stars_distribution": stars_distribution,
        "stars_percentage": stars_percentage
    }

def get_all_feedback(search_query: str = None, min_rating: int = None, workshop_id: int = None):
    """
    Retrieves all feedback platform-wide for administrators.
    Supports filtering by workshop, min_rating, and search query.
    """
    sql = """
        SELECT f.*, b.booking_number, b.booking_date,
               u.name AS customer_name, u.email AS customer_email,
               w.name AS workshop_name, w.city AS workshop_city,
               v.brand, v.model AS vehicle_model, v.registration_number
        FROM feedback f
        JOIN bookings b ON f.booking_id = b.id
        JOIN users u ON f.user_id = u.id
        JOIN workshops w ON f.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE 1=1
    """
    params = []

    if workshop_id:
        sql += " AND f.workshop_id = ?"
        params.append(int(workshop_id))

    if min_rating:
        sql += " AND f.rating >= ?"
        params.append(int(min_rating))

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (w.name LIKE ? OR u.name LIKE ? OR b.booking_number LIKE ? OR f.comments LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY f.created_at DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_platform_feedback_summary() -> dict:
    """Calculates platform-wide customer feedback metrics for administrators."""
    total_row = query_db(
        "SELECT COUNT(*) AS total_reviews, COALESCE(AVG(rating), 0.0) AS avg_rating FROM feedback",
        one=True
    )
    total_reviews = total_row["total_reviews"] if total_row else 0
    avg_rating = round(total_row["avg_rating"], 1) if total_row and total_row["avg_rating"] else 0.0

    stars_distribution = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
    stars_percentage = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}

    dist_rows = query_db("SELECT rating, COUNT(*) AS c FROM feedback GROUP BY rating")
    for r in dist_rows:
        rt = r["rating"]
        c = r["c"]
        if rt in stars_distribution:
            stars_distribution[rt] = c
            if total_reviews > 0:
                stars_percentage[rt] = round((c / total_reviews) * 100)

    return {
        "total_reviews": total_reviews,
        "avg_rating": avg_rating,
        "stars_distribution": stars_distribution,
        "stars_percentage": stars_percentage
    }
