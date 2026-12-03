"""
Admin Controller for AutoAssist using SQLAlchemy ORM exclusively.
Provides management views and controls for Admin:
- Dashboard (6 KPI metrics: Customers, Mechanics, Vehicles, Bookings, Pending, Completed)
- Manage Customers (View list)
- Manage Mechanics (View, Add, Edit, Toggle Active)
- Manage Services (View, Add, Edit, Toggle Active)
- Manage Bookings (View all, Approve, Reject, Assign Mechanic)
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash
from extensions import db
from models.models import User, Vehicle, Service, Booking
from utils.auth_decorators import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# =============================================================================
# 1. ADMIN DASHBOARD
# =============================================================================

@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Admin dashboard with the 6 database-backed stats."""
    user_id = session.get("user_id")
    admin_user = User.query.get(user_id)

    total_customers = User.query.filter_by(role="customer").count()
    total_mechanics = User.query.filter_by(role="mechanic").count()
    total_vehicles = Vehicle.query.count()
    total_bookings = Booking.query.count()
    pending_bookings = Booking.query.filter_by(status="Pending").count()
    completed_services = Booking.query.filter_by(status="Completed").count()

    recent_bookings = Booking.query.order_by(Booking.id.desc()).limit(8).all()
    active_mechanics = User.query.filter_by(role="mechanic", status="active").all()

    return render_template(
        "admin/dashboard.html",
        admin_user=admin_user,
        total_customers=total_customers,
        total_mechanics=total_mechanics,
        total_vehicles=total_vehicles,
        total_bookings=total_bookings,
        pending_bookings=pending_bookings,
        completed_services=completed_services,
        recent_bookings=recent_bookings,
        active_mechanics=active_mechanics
    )


# =============================================================================
# 2. CUSTOMER MANAGEMENT
# =============================================================================

@admin_bp.route("/customers")
@admin_required
def customers_list():
    """View customer accounts."""
    customers = User.query.filter_by(role="customer").order_by(User.id.desc()).all()
    return render_template("admin/customers.html", customers=customers)


# =============================================================================
# 3. MECHANIC MANAGEMENT
# =============================================================================

@admin_bp.route("/mechanics")
@admin_required
def mechanics_list():
    """View mechanic accounts."""
    mechanics = User.query.filter_by(role="mechanic").order_by(User.id.desc()).all()
    return render_template("admin/mechanics.html", mechanics=mechanics)


@admin_bp.route("/mechanics/add", methods=["POST"])
@admin_required
def add_mechanic():
    """Add a new mechanic account."""
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")

    if not full_name or not email or not phone or not password:
        flash("All mechanic details (name, email, phone, password) are required.", "danger")
        return redirect(url_for("admin.mechanics_list"))

    existing_user = User.query.filter((User.email == email) | (User.phone == phone)).first()
    if existing_user:
        flash("A user with this email or phone number already exists.", "danger")
        return redirect(url_for("admin.mechanics_list"))

    try:
        new_mech = User(
            full_name=full_name,
            name=full_name,
            email=email,
            phone=phone,
            role="mechanic",
            status="active"
        )
        new_mech.set_password(password)
        db.session.add(new_mech)
        db.session.commit()
        flash(f"Mechanic account '{full_name}' created successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Failed to create mechanic: {str(e)}", "danger")

    return redirect(url_for("admin.mechanics_list"))


@admin_bp.route("/mechanics/<int:mechanic_id>/toggle", methods=["POST"])
@admin_required
def toggle_mechanic(mechanic_id):
    """Toggle mechanic active status."""
    mechanic = User.query.filter_by(id=mechanic_id, role="mechanic").first_or_404()
    mechanic.status = "inactive" if mechanic.status == "active" else "active"
    db.session.commit()
    flash(f"Mechanic '{mechanic.full_name}' status updated to {mechanic.status}.", "info")
    return redirect(url_for("admin.mechanics_list"))


# =============================================================================
# 4. SERVICE MANAGEMENT
# =============================================================================

@admin_bp.route("/services")
@admin_required
def services_list():
    """View and manage offered services."""
    services = Service.query.order_by(Service.id.asc()).all()
    return render_template("admin/services.html", services=services)


@admin_bp.route("/services/add", methods=["POST"])
@admin_required
def add_service():
    """Add a new service package."""
    service_name = request.form.get("service_name", "").strip()
    description = request.form.get("description", "").strip()
    price_str = request.form.get("price", "0").strip()

    if not service_name or not price_str:
        flash("Service name and price are required.", "danger")
        return redirect(url_for("admin.services_list"))

    try:
        price = float(price_str)
        new_service = Service(
            service_name=service_name,
            name=service_name,
            description=description,
            price=price,
            base_price=price,
            is_active=True,
            active=1
        )
        db.session.add(new_service)
        db.session.commit()
        flash(f"Service '{service_name}' added successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Failed to add service: {str(e)}", "danger")

    return redirect(url_for("admin.services_list"))


@admin_bp.route("/services/<int:service_id>/edit", methods=["POST"])
@admin_required
def edit_service(service_id):
    """Edit service details."""
    service = Service.query.get_or_404(service_id)
    service_name = request.form.get("service_name", "").strip()
    description = request.form.get("description", "").strip()
    price_str = request.form.get("price", "").strip()

    if service_name:
        service.service_name = service_name
        service.name = service_name
    if description:
        service.description = description
    if price_str:
        try:
            price = float(price_str)
            service.price = price
            service.base_price = price
        except ValueError:
            pass

    db.session.commit()
    flash(f"Service '{service.service_name}' updated successfully.", "success")
    return redirect(url_for("admin.services_list"))


@admin_bp.route("/services/<int:service_id>/toggle", methods=["POST"])
@admin_required
def toggle_service(service_id):
    """Activate or deactivate a service."""
    service = Service.query.get_or_404(service_id)
    service.is_active = not service.is_active
    service.active = 1 if service.is_active else 0
    db.session.commit()
    status_str = "activated" if service.is_active else "deactivated"
    flash(f"Service '{service.service_name}' has been {status_str}.", "info")
    return redirect(url_for("admin.services_list"))


# =============================================================================
# 5. BOOKING MANAGEMENT & WORKFLOW
# =============================================================================

@admin_bp.route("/bookings")
@admin_required
def bookings_list():
    """View and manage all customer service bookings."""
    status_filter = request.args.get("status", "").strip()
    query = Booking.query
    if status_filter:
        query = query.filter_by(status=status_filter)

    bookings = query.order_by(Booking.id.desc()).all()
    active_mechanics = User.query.filter_by(role="mechanic", status="active").all()

    return render_template(
        "admin/bookings.html",
        bookings=bookings,
        selected_status=status_filter,
        active_mechanics=active_mechanics
    )


@admin_bp.route("/bookings/<int:booking_id>/approve", methods=["POST"])
@admin_required
def approve_booking(booking_id):
    """Approve a pending booking request."""
    booking = Booking.query.get_or_404(booking_id)
    if booking.status != "Pending":
        flash(f"Booking #{booking.id} cannot be approved from current status ({booking.status}).", "warning")
        return redirect(url_for("admin.bookings_list"))

    booking.status = "Approved"
    db.session.commit()
    flash(f"Booking #{booking.id} approved! You can now assign a mechanic.", "success")
    return redirect(url_for("admin.bookings_list"))


@admin_bp.route("/bookings/<int:booking_id>/reject", methods=["POST"])
@admin_required
def reject_booking(booking_id):
    """Reject a pending booking request."""
    booking = Booking.query.get_or_404(booking_id)
    booking.status = "Rejected"
    db.session.commit()
    flash(f"Booking #{booking.id} has been rejected.", "info")
    return redirect(url_for("admin.bookings_list"))


@admin_bp.route("/bookings/<int:booking_id>/assign", methods=["POST"])
@admin_required
def assign_mechanic(booking_id):
    """Assign an active mechanic to an approved booking."""
    booking = Booking.query.get_or_404(booking_id)
    mechanic_id = request.form.get("mechanic_id", type=int)

    if not mechanic_id:
        flash("Please select a mechanic to assign.", "warning")
        return redirect(url_for("admin.bookings_list"))

    mechanic = User.query.filter_by(id=mechanic_id, role="mechanic").first()
    if not mechanic:
        flash("Selected mechanic is invalid.", "danger")
        return redirect(url_for("admin.bookings_list"))

    booking.mechanic_id = mechanic.id
    booking.assigned_mechanic_id = mechanic.id
    booking.status = "Assigned"
    db.session.commit()

    flash(f"Booking #{booking.id} assigned to mechanic '{mechanic.full_name}'. Status updated to 'Assigned'.", "success")
    return redirect(url_for("admin.bookings_list"))


# =============================================================================
# 6. DATABASE INSPECTOR & SCHEMA MANAGEMENT
# =============================================================================

@admin_bp.route("/database")
@admin_bp.route("/database/overview")
@admin_required
def database_management():
    """Development Database Inspector showing tables, columns, primary/foreign keys, and record counts."""
    from database import get_db
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
    table_names = [r[0] for r in cur.fetchall()]

    tables = []
    total_records = 0
    for tname in table_names:
        cur.execute(f'SELECT COUNT(*) FROM "{tname}"')
        rec_count = cur.fetchone()[0]
        total_records += rec_count

        cur.execute(f'PRAGMA table_info("{tname}")')
        cols = cur.fetchall()

        columns = []
        primary_keys = []
        for c in cols:
            c_name = c[1]
            c_type = c[2]
            if c[5] > 0:
                primary_keys.append(c_name)
            columns.append({"name": c_name, "type": c_type})

        cur.execute(f'PRAGMA foreign_key_list("{tname}")')
        fks_raw = cur.fetchall()
        foreign_keys = []
        for fk in fks_raw:
            foreign_keys.append({
                "column": fk[3],
                "target_table": fk[2],
                "target_column": fk[4],
                "on_delete": fk[6]
            })

        tables.append({
            "name": tname,
            "record_count": rec_count,
            "primary_keys": primary_keys,
            "foreign_keys": foreign_keys,
            "columns": columns,
            "columns_count": len(columns)
        })

    return render_template(
        "admin/database/overview.html",
        tables=tables,
        total_tables=len(tables),
        total_records=total_records
    )


@admin_bp.route("/database/tables/<table_name>")
@admin_required
def view_table_records(table_name):
    """View paginated records and schema for a specific database table."""
    from database import get_db
    conn = get_db()
    cur = conn.cursor()

    # Verify table existence safely
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=? AND name NOT LIKE 'sqlite_%';", (table_name,))
    if not cur.fetchone():
        flash(f"Table '{table_name}' does not exist in the database.", "danger")
        return redirect(url_for("admin.database_management"))

    # Table metadata
    cur.execute(f'PRAGMA table_info("{table_name}")')
    cols = cur.fetchall()
    columns = []
    primary_keys = []
    for c in cols:
        is_pk = c[5] > 0
        if is_pk:
            primary_keys.append(c[1])
        columns.append({"name": c[1], "type": c[2], "is_pk": is_pk})

    cur.execute(f'PRAGMA foreign_key_list("{table_name}")')
    fks_raw = cur.fetchall()
    foreign_keys = []
    for fk in fks_raw:
        foreign_keys.append({
            "column": fk[3],
            "target_table": fk[2],
            "target_column": fk[4],
            "on_delete": fk[6]
        })

    schema = {
        "name": table_name,
        "columns": columns,
        "columns_count": len(columns),
        "primary_keys": primary_keys,
        "foreign_keys": foreign_keys
    }

    # Query params
    page = request.args.get("page", 1, type=int)
    per_page = 20
    search_query = request.args.get("q", "").strip()
    sort_by = request.args.get("sort_by", columns[0]["name"] if columns else "id").strip()
    sort_dir = request.args.get("sort_dir", "ASC").upper()

    if sort_dir not in ["ASC", "DESC"]:
        sort_dir = "ASC"

    # Verify sort column is valid
    valid_col_names = [c["name"] for c in columns]
    if sort_by not in valid_col_names:
        sort_by = valid_col_names[0] if valid_col_names else "1"

    # Search condition
    where_clause = ""
    params = []
    if search_query:
        text_cols = [c["name"] for c in columns if "TEXT" in c["type"].upper() or "CHAR" in c["type"].upper() or "VARCHAR" in c["type"].upper()]
        if not text_cols:
            text_cols = valid_col_names
        where_conditions = [f'"{col}" LIKE ?' for col in text_cols]
        where_clause = " WHERE " + " OR ".join(where_conditions)
        params = [f"%{search_query}%"] * len(text_cols)

    # Count total matching records
    cur.execute(f'SELECT COUNT(*) FROM "{table_name}"{where_clause}', params)
    total_records = cur.fetchone()[0]

    # Fetch paginated rows
    offset = (page - 1) * per_page
    query = f'SELECT * FROM "{table_name}"{where_clause} ORDER BY "{sort_by}" {sort_dir} LIMIT ? OFFSET ?'
    cur.execute(query, params + [per_page, offset])
    raw_rows = cur.fetchall()
    records = [dict(row) for row in raw_rows]

    total_pages = max(1, (total_records + per_page - 1) // per_page)

    pagination = {
        "page": page,
        "per_page": per_page,
        "total_records": total_records,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1,
        "next_page": page + 1
    }

    return render_template(
        "admin/database/table_view.html",
        table_name=table_name,
        schema=schema,
        records=records,
        pagination=pagination,
        search_query=search_query,
        sort_by=sort_by,
        sort_dir=sort_dir
    )


# =============================================================================
# 7. INVOICE & PAYMENT MANAGEMENT FOR ADMIN
# =============================================================================

@admin_bp.route("/invoices", endpoint="invoices_list")
@admin_required
def invoices_list():
    """Platform-wide financial oversight of issued service and order invoices."""
    from services.admin_service import get_all_platform_invoices
    from services.workshop_service import get_all_workshops

    search_query = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "").strip()
    selected_workshop_id = request.args.get("workshop_id", type=int)

    inv_list = get_all_platform_invoices(
        search_query=search_query,
        status_filter=selected_status,
        workshop_id=selected_workshop_id
    )

    workshops = get_all_workshops()

    return render_template(
        "admin/invoices/list.html",
        invoices=inv_list,
        workshops=workshops,
        selected_status=selected_status,
        selected_workshop_id=selected_workshop_id,
        search_query=search_query
    )


@admin_bp.route("/invoices/<int:invoice_id>", endpoint="invoice_details")
@admin_required
def invoice_details(invoice_id):
    """View full itemized invoice details and payment ledger as Admin."""
    from services.admin_service import get_admin_invoice_details
    invoice = get_admin_invoice_details(invoice_id)
    if not invoice:
        flash("Invoice not found.", "danger")
        return redirect(url_for("admin.invoices_list")), 404

    return render_template("admin/invoices/details.html", invoice=invoice, items=invoice.get("items", []))


@admin_bp.route("/invoices/<int:invoice_id>/print", endpoint="invoice_print")
@admin_required
def invoice_print(invoice_id):
    """Printable invoice receipt view for Admin."""
    from services.admin_service import get_admin_invoice_details
    invoice = get_admin_invoice_details(invoice_id)
    if not invoice:
        flash("Invoice not found.", "danger")
        return redirect(url_for("admin.invoices_list")), 404

    return render_template("customer/invoices/print.html", invoice=invoice, items=invoice.get("items", []))


@admin_bp.route("/payments", endpoint="payments_list")
@admin_required
def payments_list():
    """Audit ledger of customer payments across Cash, UPI, Card, and Bank Transfer."""
    from services.admin_service import get_all_platform_payments

    search_query = request.args.get("q", "").strip()
    selected_method = request.args.get("method", "").strip()
    selected_status = request.args.get("status", "").strip()

    payments = get_all_platform_payments(
        search_query=search_query,
        method_filter=selected_method,
        status_filter=selected_status
    )

    return render_template(
        "admin/payments/list.html",
        payments=payments,
        selected_method=selected_method,
        selected_status=selected_status,
        search_query=search_query
    )


@admin_bp.route("/orders", endpoint="orders_list")
@admin_required
def orders_list():
    """Admin oversight of tyre & accessory customer orders and invoices."""
    from services.inventory_service import get_all_orders

    search_query = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "").strip()

    orders = get_all_orders(search_query=search_query, status_filter=selected_status)

    return render_template(
        "admin/orders/list.html",
        orders=orders,
        search_query=search_query,
        selected_status=selected_status
    )

