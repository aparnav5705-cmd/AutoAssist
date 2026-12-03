"""
Admin Service for AutoAssist.
Provides system-wide metrics, governance audits, administrative management queries,
audit logging, and secure database introspection & record viewing.
"""

import math
from database import query_db, execute_db
from services.booking_service import create_notification

# =============================================================================
# 1. SYSTEM DASHBOARD METRICS
# =============================================================================

def get_admin_dashboard_stats() -> dict:
    """
    Computes comprehensive system-wide metrics for the Admin Dashboard:
    - total users
    - customers
    - workshop administrators
    - workshops
    - mechanics
    - vehicles
    - bookings
    - completed services
    - invoices
    - payments
    - feedback
    """
    total_users = query_db("SELECT COUNT(*) AS c FROM users", one=True)["c"]
    customers = query_db("SELECT COUNT(*) AS c FROM users WHERE role = 'customer'", one=True)["c"]
    workshop_admins = query_db("SELECT COUNT(*) AS c FROM users WHERE role = 'workshop_admin'", one=True)["c"]
    mechanics_users = query_db("SELECT COUNT(*) AS c FROM users WHERE role = 'mechanic'", one=True)["c"]

    workshops = query_db("SELECT COUNT(*) AS c FROM workshops", one=True)["c"]
    active_workshops = query_db("SELECT COUNT(*) AS c FROM workshops WHERE approval_status = 'approved' AND active_status = 'active'", one=True)["c"]
    pending_workshops = query_db("SELECT COUNT(*) AS c FROM workshops WHERE approval_status = 'pending'", one=True)["c"]

    mechanics = query_db("SELECT COUNT(*) AS c FROM mechanics", one=True)["c"]
    vehicles = query_db("SELECT COUNT(*) AS c FROM vehicles", one=True)["c"]
    bookings = query_db("SELECT COUNT(*) AS c FROM bookings", one=True)["c"]
    completed_services = query_db("SELECT COUNT(*) AS c FROM bookings WHERE status = 'completed'", one=True)["c"]
    in_progress_services = query_db("SELECT COUNT(*) AS c FROM bookings WHERE status = 'in_progress'", one=True)["c"]

    invoices = query_db("SELECT COUNT(*) AS c FROM invoices", one=True)["c"]
    payments = query_db("SELECT COUNT(*) AS c FROM payments WHERE payment_status = 'completed'", one=True)["c"]
    revenue_row = query_db("SELECT COALESCE(SUM(amount), 0.0) AS s FROM payments WHERE payment_status = 'completed'", one=True)
    total_revenue = round(revenue_row["s"] or 0.0, 2)

    feedback_row = query_db("SELECT COUNT(*) AS c, COALESCE(AVG(rating), 0.0) AS avg_r FROM feedback", one=True)
    feedback_count = feedback_row["c"] or 0
    avg_rating = round(feedback_row["avg_r"] or 0.0, 1)

    notifications_count = query_db("SELECT COUNT(*) AS c FROM notifications", one=True)["c"]

    return {
        "total_users": total_users,
        "customers": customers,
        "workshop_administrators": workshop_admins,
        "mechanic_users": mechanics_users,
        "workshops": workshops,
        "active_workshops": active_workshops,
        "pending_workshops": pending_workshops,
        "mechanics": mechanics,
        "vehicles": vehicles,
        "bookings": bookings,
        "completed_services": completed_services,
        "in_progress_services": in_progress_services,
        "invoices": invoices,
        "payments": payments,
        "total_revenue": total_revenue,
        "feedback": feedback_count,
        "avg_rating": avg_rating,
        "notifications_count": notifications_count
    }


# =============================================================================
# 2. ADMIN AUDIT LOGGING
# =============================================================================

def log_admin_action(admin_user_id: int, action: str, target_entity: str,
                     target_id: int = None, details: str = None, ip_address: str = None):
    """Records an administrative governance action in admin_logs."""
    try:
        execute_db(
            """INSERT INTO admin_logs (admin_user_id, action, target_entity, target_id, details, ip_address)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (admin_user_id, action, target_entity, target_id, details, ip_address or "127.0.0.1")
        )
    except Exception as e:
        # Non-critical audit logging should never crash the primary request
        import logging
        logging.getLogger(__name__).warning("Failed to record admin log: %s", e)

def get_admin_logs(limit: int = 50, search_query: str = None) -> list:
    """Retrieves recent administrative action audit trail."""
    sql = """
        SELECT l.*, u.name AS admin_name, u.email AS admin_email
        FROM admin_logs l
        JOIN users u ON l.admin_user_id = u.id
        WHERE 1=1
    """
    params = []
    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (l.action LIKE ? OR l.target_entity LIKE ? OR l.details LIKE ? OR u.name LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY l.id DESC LIMIT ?"
    params.append(limit)
    rows = query_db(sql, params)
    return [dict(r) for r in rows]


# =============================================================================
# 3. ADMINISTRATIVE ENTITY MANAGEMENT (CRUD / AUDIT)
# =============================================================================

# --- USERS ---
def get_all_users(search_query: str = None, role_filter: str = None, status_filter: str = None) -> list:
    """Retrieves platform users with search and filtering."""
    sql = """
        SELECT u.id, u.name, u.email, u.phone, u.role, u.status, u.created_at,
               (SELECT COUNT(*) FROM vehicles WHERE user_id = u.id) AS vehicle_count,
               (SELECT COUNT(*) FROM bookings WHERE user_id = u.id) AS booking_count
        FROM users u
        WHERE 1=1
    """
    params = []
    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (u.name LIKE ? OR u.email LIKE ? OR u.phone LIKE ?)"
        params.extend([term, term, term])

    if role_filter and role_filter.strip():
        sql += " AND u.role = ?"
        params.append(role_filter.strip())

    if status_filter and status_filter.strip():
        sql += " AND u.status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY u.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_user_details(user_id: int):
    """Retrieves full details of a user for admin oversight."""
    user = query_db("SELECT id, name, email, phone, role, status, created_at FROM users WHERE id = ?", (user_id,), one=True)
    if not user:
        return None
    d = dict(user)
    d["vehicles"] = [dict(v) for v in query_db("SELECT * FROM vehicles WHERE user_id = ?", (user_id,))]
    d["bookings"] = [dict(b) for b in query_db("SELECT * FROM bookings WHERE user_id = ? ORDER BY id DESC LIMIT 10", (user_id,))]
    d["invoices"] = [dict(i) for i in query_db("SELECT * FROM invoices WHERE user_id = ? ORDER BY id DESC LIMIT 10", (user_id,))]
    return d

def toggle_user_status(user_id: int, admin_user_id: int, ip_address: str = None):
    """Toggles user status between active and suspended."""
    user = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
    if not user:
        return False, "User not found."

    new_status = "suspended" if user["status"] == "active" else "active"
    execute_db("UPDATE users SET status = ? WHERE id = ?", (new_status, user_id))

    log_admin_action(
        admin_user_id=admin_user_id,
        action=f"USER_STATUS_{new_status.upper()}",
        target_entity="USER",
        target_id=user_id,
        details=f"User {user['email']} status changed from {user['status']} to {new_status}.",
        ip_address=ip_address
    )
    return True, f"User '{user['name']}' status changed to {new_status}."

# --- WORKSHOPS ---
def get_all_workshops(search_query: str = None, approval_filter: str = None, status_filter: str = None) -> list:
    """Retrieves all workshops for administrator oversight."""
    sql = """
        SELECT w.*, u.name AS owner_name, u.email AS owner_email,
               (SELECT COUNT(*) FROM mechanics WHERE workshop_id = w.id) AS mechanics_count,
               (SELECT COUNT(*) FROM services WHERE workshop_id = w.id) AS services_count,
               (SELECT COUNT(*) FROM bookings WHERE workshop_id = w.id) AS bookings_count,
               COALESCE((SELECT AVG(rating) FROM feedback WHERE workshop_id = w.id), 0.0) AS avg_rating,
               (SELECT COUNT(*) FROM feedback WHERE workshop_id = w.id) AS feedback_count
        FROM workshops w
        JOIN users u ON w.owner_id = u.id
        WHERE 1=1
    """
    params = []
    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (w.name LIKE ? OR w.city LIKE ? OR w.email LIKE ? OR u.name LIKE ?)"
        params.extend([term, term, term, term])

    if approval_filter and approval_filter.strip():
        sql += " AND w.approval_status = ?"
        params.append(approval_filter.strip())

    if status_filter and status_filter.strip():
        sql += " AND w.active_status = ?"
        params.append(status_filter.strip())

    sql += " ORDER BY w.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def update_workshop_approval(workshop_id: int, new_approval: str, admin_user_id: int, ip_address: str = None):
    """Approves, rejects, or suspends a workshop."""
    ws = query_db("SELECT * FROM workshops WHERE id = ?", (workshop_id,), one=True)
    if not ws:
        return False, "Workshop not found."

    new_approval = new_approval.lower().strip()
    if new_approval not in ("approved", "rejected", "pending", "suspended"):
        return False, "Invalid approval status."

    new_active = "active" if new_approval == "approved" else "inactive"
    execute_db(
        "UPDATE workshops SET approval_status = ?, active_status = ? WHERE id = ?",
        (new_approval, new_active, workshop_id)
    )

    log_admin_action(
        admin_user_id=admin_user_id,
        action=f"WORKSHOP_{new_approval.upper()}",
        target_entity="WORKSHOP",
        target_id=workshop_id,
        details=f"Workshop {ws['name']} approval updated to {new_approval}.",
        ip_address=ip_address
    )

    # Notify workshop owner
    create_notification(
        user_id=ws["owner_id"],
        title=f"Workshop Status: {new_approval.title()}",
        message=f"Your workshop '{ws['name']}' has been updated to '{new_approval}' by system administration.",
        notification_type="system"
    )

    return True, f"Workshop '{ws['name']}' marked as {new_approval}."

# --- MECHANICS ---
def get_all_mechanics(search_query: str = None, workshop_id: int = None, availability_filter: str = None) -> list:
    """Retrieves all mechanics across all workshops."""
    sql = """
        SELECT m.*, w.name AS workshop_name, w.city AS workshop_city,
               u.email AS user_account_email
        FROM mechanics m
        JOIN workshops w ON m.workshop_id = w.id
        LEFT JOIN users u ON m.user_id = u.id
        WHERE 1=1
    """
    params = []
    if workshop_id:
        sql += " AND m.workshop_id = ?"
        params.append(int(workshop_id))

    if availability_filter and availability_filter.strip():
        sql += " AND m.availability_status = ?"
        params.append(availability_filter.strip())

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (m.name LIKE ? OR m.specialization LIKE ? OR m.phone LIKE ? OR w.name LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY m.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

# --- SERVICES ---
def get_all_platform_services(search_query: str = None, workshop_id: int = None, category_id: int = None) -> list:
    """Retrieves all service packages listed across workshops."""
    sql = """
        SELECT s.*, w.name AS workshop_name, w.city AS workshop_city,
               c.name AS category_name, c.icon AS category_icon
        FROM services s
        JOIN workshops w ON s.workshop_id = w.id
        LEFT JOIN service_categories c ON s.category_id = c.id
        WHERE 1=1
    """
    params = []
    if workshop_id:
        sql += " AND s.workshop_id = ?"
        params.append(int(workshop_id))

    if category_id:
        sql += " AND s.category_id = ?"
        params.append(int(category_id))

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (s.name LIKE ? OR s.description LIKE ? OR w.name LIKE ?)"
        params.extend([term, term, term])

    sql += " ORDER BY s.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

# --- BOOKINGS ---
def get_all_platform_bookings(search_query: str = None, status_filter: str = None, workshop_id: int = None) -> list:
    """Retrieves all service bookings across the platform."""
    sql = """
        SELECT b.*, u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
               w.name AS workshop_name, w.city AS workshop_city,
               v.brand, v.model AS vehicle_model, v.registration_number,
               m.name AS assigned_mechanic_name
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN workshops w ON b.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        LEFT JOIN mechanics m ON b.assigned_mechanic_id = m.id
        WHERE 1=1
    """
    params = []
    if workshop_id:
        sql += " AND b.workshop_id = ?"
        params.append(int(workshop_id))

    if status_filter and status_filter.strip():
        sql += " AND b.status = ?"
        params.append(status_filter.strip())

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (b.booking_number LIKE ? OR u.name LIKE ? OR v.registration_number LIKE ? OR w.name LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY b.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

# --- INVOICES ---
def get_all_platform_invoices(search_query: str = None, status_filter: str = None, workshop_id: int = None) -> list:
    """Retrieves all billing invoices issued across workshops."""
    sql = """
        SELECT i.*, b.booking_number,
               u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
               w.name AS workshop_name,
               v.brand, v.model AS vehicle_model, v.registration_number,
               (SELECT COALESCE(SUM(amount), 0.0) FROM payments WHERE invoice_id = i.id AND payment_status = 'completed') AS paid_amount,
               (SELECT payment_method FROM payments WHERE invoice_id = i.id AND payment_status = 'completed' ORDER BY id DESC LIMIT 1) AS payment_method,
               (SELECT payment_date FROM payments WHERE invoice_id = i.id AND payment_status = 'completed' ORDER BY id DESC LIMIT 1) AS payment_date
        FROM invoices i
        JOIN bookings b ON i.booking_id = b.id
        JOIN users u ON i.user_id = u.id
        JOIN workshops w ON i.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE 1=1
    """
    params = []
    if workshop_id:
        sql += " AND i.workshop_id = ?"
        params.append(int(workshop_id))

    if status_filter and status_filter.strip():
        sql += " AND i.status = ?"
        params.append(status_filter.strip())

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (i.invoice_number LIKE ? OR b.booking_number LIKE ? OR u.name LIKE ? OR w.name LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY i.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_admin_invoice_details(invoice_id: int):
    """Retrieves full itemized invoice details for admin inspection."""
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
        WHERE i.id = ?
    """
    row = query_db(sql, (invoice_id,), one=True)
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

# --- PAYMENTS ---
def get_all_platform_payments(search_query: str = None, method_filter: str = None, status_filter: str = None) -> list:
    """Retrieves all payments processed on the platform."""
    sql = """
        SELECT p.*, i.invoice_number, i.grand_total,
               u.name AS customer_name, u.email AS customer_email,
               w.name AS workshop_name
        FROM payments p
        JOIN invoices i ON p.invoice_id = i.id
        JOIN users u ON p.user_id = u.id
        JOIN workshops w ON i.workshop_id = w.id
        WHERE 1=1
    """
    params = []
    if method_filter and method_filter.strip():
        sql += " AND p.payment_method = ?"
        params.append(method_filter.strip().lower())

    if status_filter and status_filter.strip():
        sql += " AND p.payment_status = ?"
        params.append(status_filter.strip().lower())

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (p.payment_reference LIKE ? OR p.transaction_id LIKE ? OR i.invoice_number LIKE ? OR u.name LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY p.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

# --- NOTIFICATIONS MANAGEMENT ---
def get_all_platform_notifications(search_query: str = None, type_filter: str = None, limit: int = 100) -> list:
    """Retrieves platform notifications with customer details."""
    sql = """
        SELECT n.*, u.name AS recipient_name, u.email AS recipient_email, u.role AS recipient_role
        FROM notifications n
        JOIN users u ON n.user_id = u.id
        WHERE 1=1
    """
    params = []
    if type_filter and type_filter.strip():
        sql += " AND n.notification_type = ?"
        params.append(type_filter.strip())

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (n.title LIKE ? OR n.message LIKE ? OR u.name LIKE ? OR u.email LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY n.id DESC LIMIT ?"
    params.append(limit)
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def broadcast_system_notification(title: str, message: str, notification_type: str = "system",
                                  target_role: str = None, admin_user_id: int = 1, ip_address: str = None):
    """Sends a system notification to users or a specific target role."""
    sql = "SELECT id FROM users WHERE status = 'active'"
    params = []
    if target_role and target_role.strip():
        sql += " AND role = ?"
        params.append(target_role.strip())

    target_users = query_db(sql, params)
    count = 0
    for u in target_users:
        create_notification(
            user_id=u["id"],
            title=title.strip(),
            message=message.strip(),
            notification_type=notification_type or "system"
        )
        count += 1

    log_admin_action(
        admin_user_id=admin_user_id,
        action="NOTIFICATION_BROADCAST",
        target_entity="NOTIFICATION",
        details=f"Broadcasted '{title}' to {count} users (Role filter: {target_role or 'All'}).",
        ip_address=ip_address
    )
    return True, count, f"Notification successfully broadcasted to {count} users."


# =============================================================================
# 4. ADMIN → DATABASE MANAGEMENT (SECURE INTROSPECTION & RECORD VIEWING)
# =============================================================================

def get_known_database_tables() -> list:
    """
    Retrieves dynamically validated list of all user database tables in SQLite.
    Prevents SQL injection by acting as an authoritative whitelist.
    """
    rows = query_db(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name ASC"
    )
    return [r["name"] for r in rows]

def get_all_database_tables_metadata() -> list:
    """
    Returns full structural metadata for all database tables:
    - table name
    - record count
    - columns list (name, type, notnull, default, pk)
    - primary keys list
    - foreign keys list (column, target table, target column, on_delete, on_update)
    """
    tables = get_known_database_tables()
    metadata = []

    for tbl in tables:
        # 1. Record count
        count_row = query_db(f'SELECT COUNT(*) AS c FROM "{tbl}"', one=True)
        record_count = count_row["c"] if count_row else 0

        # 2. Table columns schema
        col_rows = query_db(f'PRAGMA table_info("{tbl}")')
        columns = []
        pks = []
        for c in col_rows:
            col_dict = {
                "cid": c["cid"],
                "name": c["name"],
                "type": c["type"],
                "notnull": bool(c["notnull"]),
                "default": c["dflt_value"],
                "is_pk": bool(c["pk"])
            }
            columns.append(col_dict)
            if c["pk"]:
                pks.append(c["name"])

        # 3. Foreign keys schema
        fk_rows = query_db(f'PRAGMA foreign_key_list("{tbl}")')
        fks = []
        for fk in fk_rows:
            fks.append({
                "column": fk["from"],
                "target_table": fk["table"],
                "target_column": fk["to"],
                "on_update": fk["on_update"],
                "on_delete": fk["on_delete"]
            })

        metadata.append({
            "name": tbl,
            "record_count": record_count,
            "columns_count": len(columns),
            "columns": columns,
            "primary_keys": pks,
            "foreign_keys": fks
        })

    return metadata

def get_table_schema_metadata(table_name: str) -> dict:
    """Retrieves schema details for a specific single table."""
    known_tables = get_known_database_tables()
    if table_name not in known_tables:
        raise ValueError(f"Security Error: Table '{table_name}' does not exist in database schema.")

    count_row = query_db(f'SELECT COUNT(*) AS c FROM "{table_name}"', one=True)
    record_count = count_row["c"] if count_row else 0

    col_rows = query_db(f'PRAGMA table_info("{table_name}")')
    columns = []
    pks = []
    for c in col_rows:
        col_dict = {
            "cid": c["cid"],
            "name": c["name"],
            "type": c["type"],
            "notnull": bool(c["notnull"]),
            "default": c["dflt_value"],
            "is_pk": bool(c["pk"])
        }
        columns.append(col_dict)
        if c["pk"]:
            pks.append(c["name"])

    fk_rows = query_db(f'PRAGMA foreign_key_list("{table_name}")')
    fks = []
    for fk in fk_rows:
        fks.append({
            "column": fk["from"],
            "target_table": fk["table"],
            "target_column": fk["to"],
            "on_update": fk["on_update"],
            "on_delete": fk["on_delete"]
        })

    return {
        "name": table_name,
        "record_count": record_count,
        "columns_count": len(columns),
        "columns": columns,
        "primary_keys": pks,
        "foreign_keys": fks
    }

def get_table_records(table_name: str, search_query: str = None, page: int = 1,
                      per_page: int = 20, sort_by: str = None, sort_dir: str = "ASC"):
    """
    Fetches paginated records for a selected table with search & filtering.
    Strict Invariants:
    - table_name must be in whitelist of database tables.
    - sort_by must be a verified column in the table.
    - sort_dir must be ASC or DESC.
    - search_query parameterized across textual columns.
    - NEVER executes unrestricted raw browser SQL.
    """
    known_tables = get_known_database_tables()
    if table_name not in known_tables:
        raise ValueError(f"Security Error: Table '{table_name}' does not exist.")

    schema = get_table_schema_metadata(table_name)
    column_names = [c["name"] for c in schema["columns"]]

    # Validate sorting
    sort_column = sort_by if sort_by in column_names else (schema["primary_keys"][0] if schema["primary_keys"] else column_names[0])
    direction = "DESC" if str(sort_dir).upper() == "DESC" else "ASC"

    # Search condition across columns
    where_clauses = []
    params = []

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        text_cols = [c["name"] for c in schema["columns"] if "TEXT" in c["type"].upper() or "CHAR" in c["type"].upper() or c["name"] in ("id", "order_number", "booking_number", "invoice_number")]
        if not text_cols:
            text_cols = column_names

        sub_clauses = [f'"{col}" LIKE ?' for col in text_cols]
        where_clauses.append("(" + " OR ".join(sub_clauses) + ")")
        params.extend([term] * len(text_cols))

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    # Count total matching records
    count_query = f'SELECT COUNT(*) AS c FROM "{table_name}" {where_sql}'
    total_records = query_db(count_query, params, one=True)["c"]

    # Calculate pagination
    try:
        page = max(1, int(page))
    except (ValueError, TypeError):
        page = 1

    try:
        per_page = max(5, min(100, int(per_page)))
    except (ValueError, TypeError):
        per_page = 20

    total_pages = max(1, math.ceil(total_records / per_page))
    if page > total_pages:
        page = total_pages

    offset = (page - 1) * per_page

    # Query records safely with parameterized LIMIT & OFFSET
    data_query = f'SELECT * FROM "{table_name}" {where_sql} ORDER BY "{sort_column}" {direction} LIMIT ? OFFSET ?'
    query_params = list(params) + [per_page, offset]

    rows = query_db(data_query, query_params)
    records = [dict(r) for r in rows]

    pagination = {
        "page": page,
        "per_page": per_page,
        "total_records": total_records,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1 if page > 1 else None,
        "next_page": page + 1 if page < total_pages else None
    }

    return records, schema, pagination
