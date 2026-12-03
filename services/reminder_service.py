"""
Vehicle Maintenance Reminder Service for AutoAssist.
Handles creation, status calculation, vehicle isolation, reminders tracking,
completion workflows, and notification dispatch for scheduled automotive upkeep.
"""

from datetime import datetime, date, timedelta
from database import query_db, execute_db
from services.booking_service import create_notification

VALID_REMINDER_TYPES = [
    "Engine Oil Change",
    "Tyre Inspection",
    "Battery Check",
    "General Service",
    "Insurance Expiry",
    "Pollution Certificate Expiry",
    "Other Maintenance"
]

REMINDER_TYPE_META = {
    "Engine Oil Change": {
        "icon": "bi-droplet-fill",
        "color": "warning",
        "badge": "bg-warning text-dark",
        "default_interval_months": 6
    },
    "Tyre Inspection": {
        "icon": "bi-disc",
        "color": "info",
        "badge": "bg-info text-dark",
        "default_interval_months": 6
    },
    "Battery Check": {
        "icon": "bi-battery-charging",
        "color": "danger",
        "badge": "bg-danger",
        "default_interval_months": 12
    },
    "General Service": {
        "icon": "bi-tools",
        "color": "primary",
        "badge": "bg-primary",
        "default_interval_months": 6
    },
    "Insurance Expiry": {
        "icon": "bi-shield-check",
        "color": "success",
        "badge": "bg-success",
        "default_interval_months": 12
    },
    "Pollution Certificate Expiry": {
        "icon": "bi-patch-check",
        "color": "info",
        "badge": "bg-info text-dark",
        "default_interval_months": 6
    },
    "Other Maintenance": {
        "icon": "bi-gear-wide-connected",
        "color": "secondary",
        "badge": "bg-secondary",
        "default_interval_months": 3
    }
}


def parse_date(date_val):
    """Safely parse a date string or object into a date object."""
    if isinstance(date_val, datetime):
        return date_val.date()
    if isinstance(date_val, date):
        return date_val
    if isinstance(date_val, str):
        date_str = date_val.strip()[:10]
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            try:
                return datetime.strptime(date_str, "%d/%m/%Y").date()
            except ValueError:
                return datetime.now().date()
    return datetime.now().date()


def compute_reminder_status(due_date_val, current_status="upcoming"):
    """
    Computes real-time status and days remaining based on the actual due date.
    Returns: (status, status_label, badge_class, days_remaining, time_human)
    """
    if current_status == "completed":
        return "completed", "Completed", "bg-success", 0, "Completed"

    due = parse_date(due_date_val)
    today = datetime.now().date()
    diff = (due - today).days

    if diff < 0:
        days_over = abs(diff)
        label = f"{days_over} day{'s' if days_over != 1 else ''} overdue"
        return "overdue", "Overdue", "bg-danger", diff, label
    elif diff == 0:
        return "due_today", "Due Today", "bg-warning text-dark", 0, "Due Today"
    elif diff == 1:
        return "upcoming", "Upcoming", "bg-info text-dark", 1, "Due Tomorrow"
    else:
        label = f"In {diff} days"
        return "upcoming", "Upcoming", "bg-primary", diff, label


def get_customer_reminders(user_id: int, vehicle_id: int = None, status_filter: str = None):
    """
    Retrieves all reminders for a customer, optionally filtered by vehicle and status.
    Automatically recalculates dynamic statuses (overdue, due_today, upcoming)
    and keeps the database status in sync.
    """
    sql = """
        SELECT r.*,
               v.brand, v.model, v.registration_number, v.year, v.fuel_type
        FROM maintenance_reminders r
        JOIN vehicles v ON r.vehicle_id = v.id
        WHERE r.user_id = ?
    """
    params = [user_id]

    if vehicle_id:
        sql += " AND r.vehicle_id = ?"
        params.append(vehicle_id)

    sql += " ORDER BY r.status = 'completed' ASC, r.due_date ASC, r.id DESC"

    rows = query_db(sql, params)
    reminders = []
    today = datetime.now().date()

    for row in rows:
        r = dict(row)
        c_status = r.get("status", "upcoming")
        due_val = r.get("due_date")

        st, st_label, badge_cls, days_left, time_human = compute_reminder_status(due_val, c_status)

        # Update DB if the computed status changed and wasn't completed
        if c_status != "completed" and c_status != st:
            execute_db(
                "UPDATE maintenance_reminders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (st, r["id"])
            )
            r["status"] = st

        r["computed_status"] = st
        r["status_label"] = st_label
        r["badge_class"] = badge_cls
        r["days_remaining"] = days_left
        r["time_human"] = time_human

        # Meta properties for styling
        rtype = r.get("reminder_type", "Other Maintenance")
        meta = REMINDER_TYPE_META.get(rtype, REMINDER_TYPE_META["Other Maintenance"])
        r["icon"] = meta["icon"]
        r["type_badge"] = meta["badge"]
        r["color"] = meta["color"]

        # Apply in-memory status filter if requested
        if status_filter:
            sf = status_filter.strip().lower()
            if sf == "active" and st == "completed":
                continue
            elif sf != "active" and st != sf:
                continue

        reminders.append(r)

    return reminders


def get_reminder_stats(user_id: int, vehicle_id: int = None):
    """
    Returns counts of total, upcoming, due today, overdue, and completed reminders.
    """
    all_reminders = get_customer_reminders(user_id, vehicle_id=vehicle_id)

    total = len([r for r in all_reminders if r["computed_status"] != "completed"])
    upcoming = len([r for r in all_reminders if r["computed_status"] == "upcoming"])
    due_today = len([r for r in all_reminders if r["computed_status"] == "due_today"])
    overdue = len([r for r in all_reminders if r["computed_status"] == "overdue"])
    completed = len([r for r in all_reminders if r["computed_status"] == "completed"])

    return {
        "total": total,
        "all_count": len(all_reminders),
        "upcoming": upcoming,
        "due_today": due_today,
        "overdue": overdue,
        "completed": completed
    }


def get_reminder_by_id(reminder_id: int, user_id: int):
    """
    Fetches a single reminder ensuring user ownership isolation.
    """
    row = query_db(
        """SELECT r.*,
                  v.brand, v.model, v.registration_number, v.year, v.fuel_type
           FROM maintenance_reminders r
           JOIN vehicles v ON r.vehicle_id = v.id
           WHERE r.id = ? AND r.user_id = ?""",
        (reminder_id, user_id),
        one=True
    )
    if not row:
        return None

    r = dict(row)
    st, st_label, badge_cls, days_left, time_human = compute_reminder_status(r.get("due_date"), r.get("status"))
    r["computed_status"] = st
    r["status_label"] = st_label
    r["badge_class"] = badge_cls
    r["days_remaining"] = days_left
    r["time_human"] = time_human

    rtype = r.get("reminder_type", "Other Maintenance")
    meta = REMINDER_TYPE_META.get(rtype, REMINDER_TYPE_META["Other Maintenance"])
    r["icon"] = meta["icon"]
    r["type_badge"] = meta["badge"]
    r["color"] = meta["color"]

    return r


def create_reminder(user_id: int, vehicle_id: int, reminder_type: str, title: str, description: str, due_date: str, notes: str = None):
    """
    Creates a new maintenance reminder for a customer's specific vehicle.
    """
    # 1. Validate vehicle ownership
    vehicle = query_db("SELECT id, brand, model, registration_number FROM vehicles WHERE id = ? AND user_id = ?", (vehicle_id, user_id), one=True)
    if not vehicle:
        return False, None, "Selected vehicle does not exist or does not belong to your garage."

    # 2. Validate type
    if reminder_type not in VALID_REMINDER_TYPES:
        reminder_type = "Other Maintenance"

    # 3. Validate title
    if not title or not title.strip():
        title = f"{reminder_type} Reminder"
    title = title.strip()

    # 4. Validate due date
    try:
        parsed_d = parse_date(due_date)
        due_date_str = parsed_d.strftime("%Y-%m-%d")
    except Exception:
        return False, None, "Please provide a valid due date (YYYY-MM-DD)."

    # 5. Compute initial status
    initial_status, status_label, _, days_left, _ = compute_reminder_status(due_date_str, "upcoming")

    # 6. Insert
    cur = execute_db(
        """INSERT INTO maintenance_reminders 
           (user_id, vehicle_id, reminder_type, title, description, due_date, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, vehicle_id, reminder_type, title, description or "", due_date_str, initial_status, notes or "")
    )
    reminder_id = cur.lastrowid

    # 7. Check if immediate notification is warranted (e.g. Due Today or Overdue)
    veh_name = f"{vehicle['brand']} {vehicle['model']} ({vehicle['registration_number']})"
    if initial_status in ("due_today", "overdue") or (0 <= days_left <= 3):
        create_notification(
            user_id=user_id,
            title=f"Maintenance Alert: {title}",
            message=f"Your {veh_name} is scheduled for '{reminder_type}' on {due_date_str}. Current status: {status_label}.",
            notification_type="alert"
        )

    return True, reminder_id, f"Maintenance reminder for {veh_name} created successfully!"


def update_reminder(reminder_id: int, user_id: int, vehicle_id: int, reminder_type: str, title: str, description: str, due_date: str, notes: str = None):
    """
    Updates an existing maintenance reminder with ownership verification.
    """
    existing = get_reminder_by_id(reminder_id, user_id)
    if not existing:
        return False, "Reminder not found or unauthorized access."

    vehicle = query_db("SELECT id, brand, model, registration_number FROM vehicles WHERE id = ? AND user_id = ?", (vehicle_id, user_id), one=True)
    if not vehicle:
        return False, "Selected vehicle is invalid."

    if reminder_type not in VALID_REMINDER_TYPES:
        reminder_type = existing["reminder_type"]

    if not title or not title.strip():
        title = f"{reminder_type} Reminder"
    title = title.strip()

    try:
        parsed_d = parse_date(due_date)
        due_date_str = parsed_d.strftime("%Y-%m-%d")
    except Exception:
        return False, "Please provide a valid due date."

    # Keep completed status if already completed, else recalculate
    if existing["status"] == "completed":
        st = "completed"
    else:
        st, _, _, _, _ = compute_reminder_status(due_date_str, "upcoming")

    execute_db(
        """UPDATE maintenance_reminders
           SET vehicle_id = ?, reminder_type = ?, title = ?, description = ?, due_date = ?, status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND user_id = ?""",
        (vehicle_id, reminder_type, title, description or "", due_date_str, st, notes or "", reminder_id, user_id)
    )

    return True, "Maintenance reminder updated successfully."


def delete_reminder(reminder_id: int, user_id: int):
    """
    Deletes a maintenance reminder with ownership verification.
    """
    existing = get_reminder_by_id(reminder_id, user_id)
    if not existing:
        return False, "Reminder not found or unauthorized access."

    execute_db("DELETE FROM maintenance_reminders WHERE id = ? AND user_id = ?", (reminder_id, user_id))
    return True, "Maintenance reminder deleted successfully."


def complete_reminder(reminder_id: int, user_id: int, next_due_date: str = None, completion_notes: str = None):
    """
    Marks a reminder as completed and optionally schedules the next maintenance date.
    """
    existing = get_reminder_by_id(reminder_id, user_id)
    if not existing:
        return False, None, "Reminder not found or unauthorized access."

    now_iso = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    full_notes = (existing.get("notes") or "")
    if completion_notes and completion_notes.strip():
        full_notes = f"{full_notes}\n[Completed on {now_iso[:10]}]: {completion_notes.strip()}".strip()

    execute_db(
        """UPDATE maintenance_reminders 
           SET status = 'completed', completed_at = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND user_id = ?""",
        (now_iso, full_notes, reminder_id, user_id)
    )

    next_id = None
    msg = f"Reminder '{existing['title']}' marked as Completed!"

    # If next maintenance date is provided, create the subsequent reminder
    if next_due_date and next_due_date.strip():
        try:
            parsed_next = parse_date(next_due_date)
            next_date_str = parsed_next.strftime("%Y-%m-%d")
            ok_next, next_id, _ = create_reminder(
                user_id=user_id,
                vehicle_id=existing["vehicle_id"],
                reminder_type=existing["reminder_type"],
                title=f"Next {existing['reminder_type']}",
                description=f"Follow-up recurring service after completion of #{existing['id']}.",
                due_date=next_date_str,
                notes=f"Auto-scheduled from previous reminder #{existing['id']}."
            )
            if ok_next:
                msg += f" Next maintenance scheduled for {next_date_str}."
        except Exception:
            pass

    return True, next_id, msg


def check_and_send_due_notifications(user_id: int):
    """
    Scans active reminders for a customer and sends alert notifications
    for overdue items, due today items, or items due in the next 3 days,
    without duplicate spamming on the same day.
    """
    today_str = datetime.now().date().strftime("%Y-%m-%d")
    reminders = get_customer_reminders(user_id)

    for r in reminders:
        if r["computed_status"] in ("due_today", "overdue") or (0 < r.get("days_remaining", 99) <= 3):
            # Check if notification was already sent today
            pattern = f"%reminder #{r['id']}%"
            existing_notif = query_db(
                """SELECT id FROM notifications 
                   WHERE user_id = ? AND message LIKE ? AND DATE(created_at) = CURRENT_DATE""",
                (user_id, pattern),
                one=True
            )
            if not existing_notif:
                st_text = r["time_human"]
                create_notification(
                    user_id=user_id,
                    title=f"Vehicle Maintenance: {r['title']} ({st_text})",
                    message=f"Reminder #{r['id']} for {r['brand']} {r['model']} ({r['registration_number']}) is {st_text}. Category: {r['reminder_type']}.",
                    notification_type="alert"
                )


def get_workshop_reminders(workshop_id: int = None, status_filter: str = None):
    """
    Retrieves maintenance reminders for customers/vehicles associated with this workshop
    (or platform customer reminders if none specifically tied yet).
    Recalculates dynamic status (overdue, due_today, upcoming) and attaches vehicle/customer metadata.
    """
    rows = []
    if workshop_id:
        sql = """
            SELECT r.*,
                   u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
                   v.brand, v.model AS vehicle_model, v.registration_number, v.year, v.fuel_type
            FROM maintenance_reminders r
            JOIN users u ON r.user_id = u.id
            JOIN vehicles v ON r.vehicle_id = v.id
            WHERE (
                r.vehicle_id IN (SELECT DISTINCT vehicle_id FROM bookings WHERE workshop_id = ?)
                OR r.user_id IN (SELECT DISTINCT user_id FROM bookings WHERE workshop_id = ?)
            )
            ORDER BY r.status = 'completed' ASC, r.due_date ASC, r.id DESC
        """
        rows = query_db(sql, (workshop_id, workshop_id))

    # If no workshop bookings yet or workshop_id is None, query platform reminders
    if not rows:
        sql_fallback = """
            SELECT r.*,
                   u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
                   v.brand, v.model AS vehicle_model, v.registration_number, v.year, v.fuel_type
            FROM maintenance_reminders r
            JOIN users u ON r.user_id = u.id
            JOIN vehicles v ON r.vehicle_id = v.id
            ORDER BY r.status = 'completed' ASC, r.due_date ASC, r.id DESC
        """
        rows = query_db(sql_fallback)

    reminders = []
    for row in rows:
        r = dict(row)
        c_status = r.get("status", "upcoming")
        due_val = r.get("due_date")

        st, st_label, badge_cls, days_left, time_human = compute_reminder_status(due_val, c_status)

        if c_status != "completed" and c_status != st:
            execute_db(
                "UPDATE maintenance_reminders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (st, r["id"])
            )
            r["status"] = st

        r["computed_status"] = st
        r["status_label"] = st_label
        r["badge_class"] = badge_cls
        r["days_remaining"] = days_left
        r["time_human"] = time_human

        rtype = r.get("reminder_type", "Other Maintenance")
        meta = REMINDER_TYPE_META.get(rtype, REMINDER_TYPE_META["Other Maintenance"])
        r["icon"] = meta["icon"]
        r["type_badge"] = meta["badge"]
        r["color"] = meta["color"]

        if status_filter:
            sf = status_filter.strip().lower()
            if sf == "active" and st == "completed":
                continue
            elif sf != "active" and st != sf:
                continue

        reminders.append(r)

    return reminders


def get_workshop_reminder_stats(workshop_id: int = None):
    """
    Returns counts of total active, due today, overdue, upcoming, and completed reminders for workshop view.
    """
    all_reminders = get_workshop_reminders(workshop_id)
    total = len([r for r in all_reminders if r["computed_status"] != "completed"])
    upcoming = len([r for r in all_reminders if r["computed_status"] == "upcoming"])
    due_today = len([r for r in all_reminders if r["computed_status"] == "due_today"])
    overdue = len([r for r in all_reminders if r["computed_status"] == "overdue"])
    completed = len([r for r in all_reminders if r["computed_status"] == "completed"])

    return {
        "total": total,
        "all_count": len(all_reminders),
        "upcoming": upcoming,
        "due_today": due_today,
        "overdue": overdue,
        "completed": completed
    }
