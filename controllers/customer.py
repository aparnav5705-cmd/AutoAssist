"""
Customer Controller for AutoAssist using SQLAlchemy ORM & Service Layer.
Provides comprehensive routes and views for vehicle owners:
- Dashboard (vehicle summary, recent booking milestones)
- Profile Viewing, Editing & Password Change
- Vehicle Garage (Add, View details, Edit, Safe Delete own vehicles)
- Workshop Browsing & Workshop Details
- Service Catalog & Service Booking
- Doorstep Pickup & Drop Requests
- 24/7 Roadside Assistance Requests
- Invoices & Payment Receipts
- Tyres & Accessories Discovery
- Service Tracking & History
- Customer Notifications
"""

from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from extensions import db
from models.models import User, Vehicle, Service, Booking, Workshop
from utils.auth_decorators import customer_required
from services.customer_service import (
    get_customer_profile,
    update_customer_profile,
    change_customer_password
)
from services.vehicle_service import (
    add_vehicle as add_vehicle_svc,
    get_vehicle_by_id,
    update_vehicle as update_vehicle_svc,
    delete_vehicle as delete_vehicle_svc
)

customer_bp = Blueprint("customer", __name__, url_prefix="/customer")


# =============================================================================
# 1. CUSTOMER DASHBOARD & PROFILE
# =============================================================================

@customer_bp.route("/dashboard")
@customer_required
def dashboard():
    """Customer protected dashboard."""
    user_id = session.get("user_id")
    customer = User.query.get_or_404(user_id)

    vehicles = Vehicle.query.filter_by(user_id=user_id).all()
    bookings = Booking.query.filter_by(user_id=user_id).order_by(Booking.id.desc()).all()

    active_bookings = [b for b in bookings if b.status.lower() in ("pending", "confirmed", "approved", "assigned", "in_progress", "in progress", "ready_for_pickup", "ready_for_delivery")]
    completed_bookings = [b for b in bookings if b.status.lower() in ("completed", "closed")]

    from services.invoice_service import get_customer_invoices
    from services.assistance_service import get_customer_roadside_requests
    from services.reminder_service import get_reminder_stats, get_customer_reminders, check_and_send_due_notifications

    check_and_send_due_notifications(user_id)
    reminder_stats = get_reminder_stats(user_id)
    reminders_list = get_customer_reminders(user_id)

    invoices_list = get_customer_invoices(user_id)
    roadside_requests = get_customer_roadside_requests(user_id)

    try:
        from database import query_db
        workshops_list = query_db("""
            SELECT w.*, 
                   COALESCE(ROUND(AVG(f.rating), 1), 5.0) AS avg_rating,
                   COUNT(f.id) AS review_count
            FROM workshops w
            LEFT JOIN feedback f ON f.workshop_id = w.id
            WHERE (w.approval_status = 'approved' OR w.status = 'active')
              AND (w.active_status = 'active' OR w.active_status IS NULL)
            GROUP BY w.id
            ORDER BY w.name ASC
        """)
        total_orders = query_db("SELECT COUNT(*) AS c FROM accessory_orders WHERE user_id = ?", (user_id,), one=True)["c"]
        orders_list = query_db("SELECT * FROM accessory_orders WHERE user_id = ? ORDER BY id DESC", (user_id,))
    except Exception:
        workshops_list = []
        total_orders = 0
        orders_list = []

    pending_invoices = [i for i in invoices_list if i.get("status") != "paid"]
    active_roadside_count = sum(1 for r in roadside_requests if r.get("status") not in ("completed", "cancelled"))

    return render_template(
        "customer/dashboard.html",
        customer=customer,
        user=customer,
        vehicles=vehicles,
        active_bookings=active_bookings,
        completed_bookings=completed_bookings,
        total_vehicles=len(vehicles),
        total_bookings=len(bookings),
        total_invoices=len(invoices_list),
        total_orders=total_orders,
        orders=orders_list,
        invoices=invoices_list,
        workshops=workshops_list,
        total_workshops=len(workshops_list),
        roadside_requests=roadside_requests,
        active_roadside_count=active_roadside_count,
        total_roadside_requests=len(roadside_requests),
        recent_invoices=invoices_list[:5],
        pending_invoices=pending_invoices,
        pending_payments_count=len(pending_invoices),
        reminder_stats=reminder_stats,
        reminders=reminders_list
    )


@customer_bp.route("/profile")
@customer_required
def profile():
    """View customer profile."""
    user_id = session.get("user_id")
    customer = User.query.get_or_404(user_id)
    vehicles = Vehicle.query.filter_by(user_id=user_id).all()
    return render_template(
        "customer/profile.html",
        customer=customer,
        user=customer,
        vehicles_count=len(vehicles)
    )


@customer_bp.route("/profile/edit", methods=["GET", "POST"])
@customer_bp.route("/edit-profile", methods=["GET", "POST"])
@customer_required
def edit_profile():
    """Edit customer profile information."""
    user_id = session.get("user_id")
    customer = User.query.get_or_404(user_id)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()

        ok, msg = update_customer_profile(user_id, name, email, phone)
        if ok:
            session["user_name"] = name
            session["user_email"] = email
            flash(msg, "success")
            return redirect(url_for("customer.profile"))
        else:
            flash(msg, "danger")
            return render_template("customer/edit_profile.html", user=customer, customer=customer)

    return render_template("customer/edit_profile.html", user=customer, customer=customer)


@customer_bp.route("/profile/change-password", methods=["GET", "POST"])
@customer_bp.route("/change-password", methods=["GET", "POST"])
@customer_required
def change_password():
    """Change customer account password."""
    user_id = session.get("user_id")

    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        ok, msg = change_customer_password(user_id, current_password, new_password, confirm_password)
        if ok:
            flash(msg, "success")
            return redirect(url_for("customer.profile"))
        else:
            flash(msg, "danger")

    return render_template("customer/change_password.html")


# =============================================================================
# 2. VEHICLE GARAGE MANAGEMENT
# =============================================================================

@customer_bp.route("/vehicles")
@customer_required
def vehicles():
    """List customer's registered vehicles."""
    user_id = session.get("user_id")
    customer_vehicles = Vehicle.query.filter_by(user_id=user_id).order_by(Vehicle.id.desc()).all()
    return render_template("customer/vehicles/list.html", vehicles=customer_vehicles)


@customer_bp.route("/vehicles/<int:vehicle_id>")
@customer_required
def vehicle_details(vehicle_id):
    """View details for a single owned vehicle."""
    user_id = session.get("user_id")
    vehicle, err_msg, status_code = get_vehicle_by_id(vehicle_id, user_id)
    if not vehicle:
        flash(err_msg, "danger" if status_code != 403 else "warning")
        return redirect(url_for("customer.vehicles")), status_code

    vehicle_obj = Vehicle.query.get(vehicle_id)
    bookings = Booking.query.filter_by(vehicle_id=vehicle_id).order_by(Booking.id.desc()).all()

    return render_template(
        "customer/vehicles/details.html",
        vehicle=vehicle_obj,
        bookings=bookings
    )


def _extract_vehicle_fields(form, fallback_obj=None):
    """Extract and normalize vehicle form inputs including custom fallback fields."""
    vehicle_type = form.get("vehicle_type", "").strip()
    if not vehicle_type and fallback_obj is not None:
        vehicle_type = getattr(fallback_obj, "vehicle_type", "") or ""

    brand = form.get("brand", "").strip() or form.get("make", "").strip()
    if brand == "__other__":
        brand = form.get("custom_brand", "").strip()
    if not brand and fallback_obj is not None:
        brand = fallback_obj.brand

    model = form.get("model", "").strip()
    if model == "__other__":
        model = form.get("custom_model", "").strip()
    if not model and fallback_obj is not None:
        model = fallback_obj.model

    variant = form.get("variant", "").strip()
    if not variant and fallback_obj is not None:
        variant = fallback_obj.variant or ""

    year_str = form.get("manufacturing_year", "").strip() or form.get("year", "").strip()
    if not year_str and fallback_obj is not None:
        year_str = str(fallback_obj.year)

    fuel_type = form.get("fuel_type", "").strip()
    if not fuel_type:
        fuel_type = (fallback_obj.fuel_type if fallback_obj is not None else "Petrol") or "Petrol"

    color = form.get("color", "").strip()
    if not color and fallback_obj is not None:
        color = fallback_obj.color or ""

    odometer = form.get("odometer", "").strip()
    if not odometer:
        odometer = str(fallback_obj.odometer) if fallback_obj is not None else "0"

    registration_number = form.get("registration_number", "").strip().upper()
    if not registration_number and fallback_obj is not None:
        registration_number = fallback_obj.registration_number

    vin = form.get("vin", "").strip()
    if not vin and fallback_obj is not None:
        vin = fallback_obj.vin

    return {
        "vehicle_type": vehicle_type,
        "brand": brand,
        "model": model,
        "variant": variant,
        "manufacturing_year": year_str,
        "fuel_type": fuel_type,
        "color": color,
        "odometer": odometer,
        "registration_number": registration_number,
        "vin": vin,
    }


@customer_bp.route("/vehicles/add", methods=["GET", "POST"])
@customer_required
def add_vehicle():
    """Register a new vehicle (Car or Two-Wheeler) under customer's account."""
    user_id = session.get("user_id")

    if request.method == "POST":
        fields = _extract_vehicle_fields(request.form)
        ok, vehicle_id, msg = add_vehicle_svc(user_id=user_id, **fields)

        if ok:
            flash(msg, "success")
            return redirect(url_for("customer.vehicles"))
        else:
            flash(msg, "danger")
            return render_template("customer/vehicles/add.html", form_data=request.form), 400

    return render_template("customer/vehicles/add.html", form_data={})


@customer_bp.route("/vehicles/<int:vehicle_id>/edit", methods=["GET", "POST"])
@customer_required
def edit_vehicle(vehicle_id):
    """Edit vehicle information owned by logged-in customer."""
    user_id = session.get("user_id")
    vehicle_obj = Vehicle.query.get_or_404(vehicle_id)

    if vehicle_obj.user_id != user_id:
        flash("You do not have permission to access this vehicle.", "danger")
        return redirect(url_for("customer.vehicles")), 403

    if request.method == "POST":
        fields = _extract_vehicle_fields(request.form, fallback_obj=vehicle_obj)
        ok, msg = update_vehicle_svc(vehicle_id=vehicle_id, user_id=user_id, **fields)

        if ok:
            flash(msg, "success")
            return redirect(url_for("customer.vehicles"))
        else:
            flash(msg, "danger")
            return render_template("customer/vehicles/edit.html", vehicle=vehicle_obj), 400

    return render_template("customer/vehicles/edit.html", vehicle=vehicle_obj)


@customer_bp.route("/vehicles/<int:vehicle_id>/delete", methods=["POST"])
@customer_required
def delete_vehicle(vehicle_id):
    """Safely delete owned vehicle if no active or historical bookings exist."""
    user_id = session.get("user_id")
    ok, msg = delete_vehicle_svc(vehicle_id, user_id)
    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for("customer.vehicles"))


# =============================================================================
# 3. WORKSHOP DISCOVERY
# =============================================================================

@customer_bp.route("/workshops")
@customer_required
def workshops():
    """Browse accredited workshops."""
    search_query = request.args.get("q", "").strip()
    city = request.args.get("city", "").strip()

    sql = """
        SELECT w.*, 
               COALESCE(AVG(f.rating), 5.0) AS avg_rating,
               COUNT(f.id) AS review_count
        FROM workshops w
        LEFT JOIN feedback f ON f.workshop_id = w.id
        WHERE w.approval_status = 'approved' AND w.active_status = 'active'
    """
    params = []
    if search_query:
        sql += " AND (w.name LIKE ? OR w.description LIKE ?)"
        params.extend([f"%{search_query}%", f"%{search_query}%"])
    if city:
        sql += " AND w.city LIKE ?"
        params.append(f"%{city}%")

    sql += " GROUP BY w.id ORDER BY w.id ASC"

    from database import query_db
    workshops_list = query_db(sql, params)
    return render_template(
        "customer/workshops/list.html",
        workshops=workshops_list,
        search_query=search_query,
        city=city
    )


@customer_bp.route("/workshops/<int:workshop_id>")
@customer_required
def workshop_details(workshop_id):
    """View details, services, and feedback for a workshop."""
    from services.booking_service import get_workshop_public_details
    workshop = get_workshop_public_details(workshop_id)
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("customer.workshops")), 404

    return render_template(
        "customer/workshops/details.html",
        workshop=workshop,
        services=workshop.get("services", []),
        feedback_list=workshop.get("reviews", []),
        avg_rating=workshop.get("avg_rating", 5.0),
        review_count=workshop.get("review_count", 0)
    )


# =============================================================================
# 4. SERVICE BROWSING & BOOKING CREATION
# =============================================================================

@customer_bp.route("/services")
@customer_required
def services():
    """Browse active service packages with optional vehicle category filter."""
    selected_vehicle_type = request.args.get("vehicle_type", "").strip()
    query = Service.query.filter_by(is_active=True)
    if selected_vehicle_type in ("Car", "Two-Wheeler"):
        query = query.filter(
            (Service.vehicle_type == selected_vehicle_type) | (Service.vehicle_type == "Both")
        )
    active_services = query.order_by(Service.id.asc()).all()
    return render_template(
        "customer/services.html",
        services=active_services,
        selected_vehicle_type=selected_vehicle_type
    )


@customer_bp.route("/bookings/new", methods=["GET", "POST"])
@customer_required
def new_booking():
    """Create a new service booking request for Cars or Two-Wheelers."""
    user_id = session.get("user_id")
    customer_vehicles = Vehicle.query.filter_by(user_id=user_id).order_by(Vehicle.id.desc()).all()
    active_workshops = Workshop.query.filter(
        (Workshop.approval_status == 'approved') | (Workshop.status == 'active'),
        (Workshop.active_status == 'active') | (Workshop.status == 'active')
    ).order_by(Workshop.id.asc()).all()
    active_services = Service.query.filter_by(is_active=True).order_by(Service.id.asc()).all()

    selected_service_id = request.args.get("service_id", type=int)
    selected_workshop_id = request.args.get("workshop_id", type=int)
    selected_vehicle_id = request.args.get("vehicle_id", type=int)
    selected_category = request.args.get("category", "").strip()

    if selected_service_id:
        srv = Service.query.get(selected_service_id)
        if srv:
            if not selected_workshop_id:
                selected_workshop_id = srv.workshop_id
            if not selected_category and srv.vehicle_type in ("Car", "Two-Wheeler"):
                selected_category = srv.vehicle_type

    def _render_booking_form(status_code=200, extra_workshop_id=None):
        return render_template(
            "customer/bookings/new.html",
            workshops=active_workshops,
            vehicles=customer_vehicles,
            services=active_services,
            selected_workshop_id=extra_workshop_id or selected_workshop_id,
            selected_service_id=selected_service_id,
            selected_vehicle_id=selected_vehicle_id,
            selected_category=selected_category
        ), status_code

    if request.method == "POST":
        vehicle_mode = request.form.get("vehicle_mode", "existing").strip()
        vehicle_id = request.form.get("vehicle_id", type=int)
        workshop_id = request.form.get("workshop_id", type=int)
        booking_type = request.form.get("booking_type", "normal").strip()
        booking_date = request.form.get("booking_date", "").strip()
        preferred_time_slot = request.form.get("preferred_time_slot", "10:00 AM").strip()
        notes = request.form.get("notes", "").strip()
        service_description = request.form.get("service_description", "").strip()
        pickup_address = request.form.get("pickup_address", "").strip() or None
        dropoff_address = request.form.get("dropoff_address", "").strip() or None

        # Allow inline new vehicle registration during booking if chosen or if user has no saved vehicles
        if vehicle_mode == "new" or (not vehicle_id and request.form.get("registration_number")):
            v_fields = _extract_vehicle_fields(request.form)
            ok_v, new_vid, msg_v = add_vehicle_svc(user_id=user_id, **v_fields)
            if not ok_v:
                flash(msg_v, "danger")
                return _render_booking_form(400, workshop_id)
            vehicle_id = new_vid
            customer_vehicles = Vehicle.query.filter_by(user_id=user_id).order_by(Vehicle.id.desc()).all()

        if not vehicle_id:
            flash("Please select a vehicle or enter new vehicle details.", "danger")
            return _render_booking_form(400, workshop_id)

        if not workshop_id:
            flash("Please select a workshop.", "danger")
            return _render_booking_form(400)

        service_ids = request.form.getlist("service_ids") or request.form.getlist("service_ids[]") or request.form.getlist("service_id") or request.form.getlist("service_id[]")
        if not service_ids and request.form.get("service_id"):
            service_ids = [request.form.get("service_id")]

        from services.booking_service import create_booking
        ok, b_id, b_num, msg = create_booking(
            user_id=user_id,
            workshop_id=workshop_id,
            vehicle_id=vehicle_id,
            booking_type=booking_type,
            booking_date=booking_date,
            preferred_time_slot=preferred_time_slot,
            service_ids=service_ids,
            service_description=service_description,
            pickup_address=pickup_address,
            dropoff_address=dropoff_address,
            notes=notes
        )

        if ok:
            flash(f"Booking request submitted successfully! Reference #{b_num}", "success")
            return redirect(url_for("customer.bookings"))
        else:
            flash(msg, "danger")
            return _render_booking_form(400, workshop_id)

    return _render_booking_form(200)[0]





@customer_bp.route("/bookings/<int:booking_id>")
@customer_required
def booking_details(booking_id):
    """View details for a specific customer booking with strict ownership check."""
    user_id = session.get("user_id")
    from services.booking_service import get_customer_booking_details
    booking_detail = get_customer_booking_details(booking_id, user_id)
    if not booking_detail:
        flash("Booking not found or unauthorized access.", "danger")
        return redirect(url_for("customer.bookings"))

    from database import query_db
    from services.invoice_service import get_customer_invoice_details
    invoice_row = query_db("SELECT id FROM invoices WHERE booking_id = ?", (booking_id,), one=True)
    invoice_dict = get_customer_invoice_details(invoice_row["id"], user_id=user_id) if invoice_row else None

    return render_template(
        "customer/bookings/details.html",
        booking=booking_detail,
        services=booking_detail.get("services", []),
        history=booking_detail.get("status_history", []),
        feedback=booking_detail.get("feedback"),
        invoice=invoice_dict
    )


@customer_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@customer_required
def cancel_booking(booking_id):
    """Cancel a pending booking."""
    user_id = session.get("user_id")
    reason = request.form.get("cancellation_reason", "").strip() or request.form.get("reason", "").strip() or "Cancelled by customer"
    from services.booking_service import cancel_customer_booking
    ok, msg = cancel_customer_booking(booking_id, user_id, reason)
    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for("customer.booking_details", booking_id=booking_id))





# =============================================================================
# 6. ROADSIDE ASSISTANCE
# =============================================================================

@customer_bp.route("/roadside")
@customer_required
def roadside_list():
    """List customer roadside assistance requests."""
    user_id = session.get("user_id")
    from services.assistance_service import get_customer_roadside_requests
    requests_list = get_customer_roadside_requests(user_id)
    return render_template("customer/roadside/list.html", requests=requests_list)


@customer_bp.route("/roadside/new", methods=["GET", "POST"])
@customer_required
def new_roadside():
    """Request roadside emergency assistance."""
    user_id = session.get("user_id")
    from database import query_db
    workshops_list = query_db("SELECT id, name FROM workshops WHERE approval_status = 'approved' AND active_status = 'active'")
    customer_vehicles = Vehicle.query.filter_by(user_id=user_id).all()
    customer_user = User.query.get(user_id)

    if request.method == "POST":
        location_address = request.form.get("location_address", "").strip()
        issue_category = request.form.get("issue_category", "").strip()
        issue_description = request.form.get("issue_description", "").strip()
        contact_phone = request.form.get("contact_phone", "").strip()
        workshop_id = request.form.get("workshop_id", type=int)
        vehicle_id = request.form.get("vehicle_id", type=int)

        full_issue = f"[{issue_category}] {issue_description}".strip() if issue_category and issue_category not in issue_description else issue_description

        from services.assistance_service import create_roadside_request
        ok, req_id, msg = create_roadside_request(
            user_id=user_id,
            workshop_id=workshop_id or 1,
            vehicle_id=vehicle_id,
            location_address=location_address,
            issue_description=full_issue,
            contact_phone=contact_phone
        )
        if ok:
            flash(msg, "success")
            return redirect(url_for("customer.roadside_list"))
        else:
            flash(msg, "danger")

    return render_template(
        "customer/roadside/new.html",
        workshops=workshops_list,
        vehicles=customer_vehicles,
        profile=customer_user
    )


@customer_bp.route("/roadside/<int:request_id>")
@customer_required
def roadside_details(request_id):
    """View roadside emergency tracking."""
    user_id = session.get("user_id")
    from database import query_db
    from services.assistance_service import calculate_roadside_progress
    req = query_db(
        """SELECT r.*, w.name AS workshop_name, w.phone AS workshop_phone,
                  v.brand, v.model AS vehicle_model, v.registration_number,
                  m.name AS mechanic_name, m.phone AS mechanic_phone
           FROM roadside_assistance_requests r
           LEFT JOIN workshops w ON r.workshop_id = w.id
           LEFT JOIN vehicles v ON r.vehicle_id = v.id
           LEFT JOIN mechanics m ON r.assigned_mechanic_id = m.id
           WHERE r.id = ? AND r.user_id = ?""",
        (request_id, user_id),
        one=True
    )
    if not req:
        flash("Roadside request not found.", "danger")
        return redirect(url_for("customer.roadside_list")), 404

    progress = calculate_roadside_progress(req["status"])
    req_dict = dict(req)
    req_dict["progress"] = progress
    return render_template("customer/roadside/details.html", req=req_dict, request_data=req_dict, progress=progress)


@customer_bp.route("/roadside/<int:request_id>/cancel", methods=["POST"])
@customer_required
def cancel_roadside(request_id):
    """Cancel roadside emergency request."""
    user_id = session.get("user_id")
    from services.assistance_service import cancel_roadside_request
    ok, msg = cancel_roadside_request(request_id, user_id)
    if ok:
        flash("Emergency assistance callout has been cancelled.", "info")
    else:
        flash(msg, "warning")
    return redirect(url_for("customer.roadside_list"))


# =============================================================================
# 7. INVOICES & BILLING
# =============================================================================

@customer_bp.route("/invoices")
@customer_required
def invoices():
    """View customer invoices."""
    user_id = session.get("user_id")
    from services.invoice_service import get_customer_invoices
    invoices_list = get_customer_invoices(user_id)
    return render_template("customer/invoices/list.html", invoices=invoices_list)


@customer_bp.route("/invoices/<int:invoice_id>")
@customer_required
def invoice_details(invoice_id):
    """View invoice details."""
    user_id = session.get("user_id")
    from services.invoice_service import get_customer_invoice_details
    invoice = get_customer_invoice_details(invoice_id, user_id=user_id)
    if not invoice:
        flash("Invoice not found or unauthorized.", "danger")
        return redirect(url_for("customer.invoices")), 404

    items = invoice.get("items", [])
    return render_template("customer/invoices/details.html", invoice=invoice, items=items)


@customer_bp.route("/invoices/<int:invoice_id>/print")
@customer_required
def print_invoice(invoice_id):
    """Printable invoice receipt view."""
    user_id = session.get("user_id")
    from services.invoice_service import get_customer_invoice_details
    invoice = get_customer_invoice_details(invoice_id, user_id=user_id)
    if not invoice:
        flash("Invoice not found or unauthorized.", "danger")
        return redirect(url_for("customer.invoices")), 404

    items = invoice.get("items", [])
    return render_template("customer/invoices/print.html", invoice=invoice, items=items)


@customer_bp.route("/invoices/<int:invoice_id>/pay", methods=["POST"])
@customer_required
def pay_invoice(invoice_id):
    """Record customer payment for an invoice."""
    user_id = session.get("user_id")
    from services.invoice_service import get_customer_invoice_details, record_payment
    invoice = get_customer_invoice_details(invoice_id, user_id=user_id)
    if not invoice:
        flash("Invoice not found or unauthorized.", "danger")
        return redirect(url_for("customer.invoices")), 404

    # Prevent duplicate payment if invoice is already paid
    if invoice["status"] == "paid" or invoice["balance_due"] <= 0:
        flash(f"Invoice #{invoice['invoice_number']} has already been fully paid. Duplicate payment is not allowed.", "warning")
        return redirect(url_for("customer.invoice_details", invoice_id=invoice_id))

    action = request.form.get("action", "pay").strip().lower()
    if action in ("cancel", "fail"):
        flash(f"Payment was cancelled or failed. Invoice #{invoice['invoice_number']} remains Payment Pending. You can retry at any time.", "warning")
        return redirect(url_for("customer.invoice_details", invoice_id=invoice_id))

    amount = request.form.get("amount", type=float)
    if amount is None or amount <= 0:
        amount = float(invoice["balance_due"])

    payment_method = request.form.get("payment_method", "card").strip()
    transaction_id = request.form.get("transaction_id", "").strip()

    ok, payment_id, msg = record_payment(
        invoice_id=invoice_id,
        amount=amount,
        payment_method=payment_method,
        recorded_by_user_id=user_id,
        transaction_id=transaction_id
    )
    if ok:
        flash(f"Payment of ₹{amount:.2f} completed successfully! Your service bill is settled and your Official Paid Invoice Receipt is ready.", "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("customer.invoice_details", invoice_id=invoice_id))


# =============================================================================
# 8. NOTIFICATIONS & FEEDBACK
# =============================================================================

@customer_bp.route("/notifications")
@customer_required
def notifications():
    """View user notifications."""
    user_id = session.get("user_id")
    from database import query_db, execute_db
    notifs = query_db("SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    execute_db("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
    return render_template("customer/notifications.html", notifications=notifs)


@customer_bp.route("/notifications/<int:notification_id>/read", methods=["POST"], endpoint="read_notification")
@customer_required
def read_notification(notification_id):
    """Mark single notification as read."""
    user_id = session.get("user_id")
    from services.booking_service import mark_notification_as_read
    mark_notification_as_read(notification_id, user_id)
    return redirect(url_for("customer.notifications"))


@customer_bp.route("/notifications/read-all", methods=["POST"])
@customer_required
def read_all_notifications():
    """Mark all notifications as read."""
    user_id = session.get("user_id")
    from services.booking_service import mark_all_notifications_as_read
    mark_all_notifications_as_read(user_id)
    flash("All notifications marked as read", "success")
    return redirect(url_for("customer.notifications"))


@customer_bp.route("/bookings/<int:booking_id>/feedback", methods=["POST"])
@customer_required
def submit_booking_feedback(booking_id):
    """Submit customer feedback and rating for a completed booking."""
    user_id = session.get("user_id")
    rating = request.form.get("rating", type=int) or 5
    comments = request.form.get("comments", "").strip()

    from services.feedback_service import submit_feedback
    ok, fb_id, msg = submit_feedback(user_id=user_id, booking_id=booking_id, rating=rating, comments=comments)
    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("customer.booking_details", booking_id=booking_id))


# =============================================================================
# 10. BOOKINGS HISTORY & STATUS TRACKING
# =============================================================================

@customer_bp.route("/bookings")
@customer_required
def bookings():
    """View customer's booking history and active tracking."""
    user_id = session.get("user_id")
    from services.booking_service import get_customer_bookings
    customer_bookings = get_customer_bookings(user_id)
    return render_template("customer/bookings/list.html", bookings=customer_bookings)


@customer_bp.route("/history")
@customer_required
def history():
    """View completed service history."""
    user_id = session.get("user_id")
    completed_records = Booking.query.filter(
        Booking.user_id == user_id,
        Booking.status.in_(["completed", "Completed", "closed", "Closed"])
    ).order_by(Booking.id.desc()).all()
    return render_template("customer/history.html", bookings=completed_records)


@customer_bp.route("/orders-history", endpoint="orders_history")
@customer_bp.route("/orders/history")
@customer_required
def orders_history():
    """Compatibility endpoint for orders history redirecting to dashboard."""
    return redirect(url_for("customer.dashboard"))


# =============================================================================
# 11. VEHICLE MAINTENANCE REMINDERS
# =============================================================================

@customer_bp.route("/maintenance-reminders", endpoint="maintenance_reminders")
@customer_bp.route("/reminders", endpoint="reminders")
@customer_required
def maintenance_reminders():
    """View customer's vehicle maintenance reminders with status filtering."""
    user_id = session.get("user_id")
    customer = User.query.get_or_404(user_id)
    vehicles = Vehicle.query.filter_by(user_id=user_id).all()

    vehicle_id_arg = request.args.get("vehicle_id", type=int)
    status_filter = request.args.get("status", "all").strip().lower()

    from services.reminder_service import (
        get_customer_reminders,
        get_reminder_stats,
        check_and_send_due_notifications,
        VALID_REMINDER_TYPES,
        REMINDER_TYPE_META
    )

    check_and_send_due_notifications(user_id)

    filter_param = None if status_filter in ("all", "") else status_filter
    reminders = get_customer_reminders(user_id, vehicle_id=vehicle_id_arg, status_filter=filter_param)
    stats = get_reminder_stats(user_id, vehicle_id=vehicle_id_arg)

    selected_vehicle = None
    if vehicle_id_arg:
        selected_vehicle = next((v for v in vehicles if v.id == vehicle_id_arg), None)

    return render_template(
        "customer/reminders/list.html",
        customer=customer,
        vehicles=vehicles,
        reminders=reminders,
        stats=stats,
        selected_vehicle=selected_vehicle,
        selected_vehicle_id=vehicle_id_arg,
        selected_status=status_filter,
        reminder_types=VALID_REMINDER_TYPES,
        type_meta=REMINDER_TYPE_META
    )


@customer_bp.route("/maintenance-reminders/new", methods=["GET", "POST"], endpoint="new_reminder")
@customer_bp.route("/reminders/new", methods=["GET", "POST"])
@customer_required
def new_reminder():
    """Create a new vehicle maintenance reminder."""
    user_id = session.get("user_id")
    customer = User.query.get_or_404(user_id)
    vehicles = Vehicle.query.filter_by(user_id=user_id).all()

    from services.reminder_service import create_reminder, VALID_REMINDER_TYPES, REMINDER_TYPE_META

    if request.method == "POST":
        vehicle_id = request.form.get("vehicle_id", type=int)
        reminder_type = request.form.get("reminder_type", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        due_date = request.form.get("due_date", "").strip()
        notes = request.form.get("notes", "").strip()

        if not vehicle_id:
            flash("Please select a registered vehicle for this reminder.", "danger")
            return redirect(url_for("customer.new_reminder"))

        if not due_date:
            flash("Please enter a maintenance due date.", "danger")
            return redirect(url_for("customer.new_reminder", vehicle_id=vehicle_id))

        ok, rem_id, msg = create_reminder(
            user_id=user_id,
            vehicle_id=vehicle_id,
            reminder_type=reminder_type,
            title=title,
            description=description,
            due_date=due_date,
            notes=notes
        )

        if ok:
            flash(msg, "success")
            return redirect(url_for("customer.maintenance_reminders", vehicle_id=vehicle_id))
        else:
            flash(msg, "danger")
            return redirect(url_for("customer.new_reminder", vehicle_id=vehicle_id))

    preselect_vehicle_id = request.args.get("vehicle_id", type=int)
    preselect_type = request.args.get("type", "General Service").strip()

    return render_template(
        "customer/reminders/form.html",
        customer=customer,
        vehicles=vehicles,
        reminder=None,
        preselect_vehicle_id=preselect_vehicle_id,
        preselect_type=preselect_type,
        reminder_types=VALID_REMINDER_TYPES,
        type_meta=REMINDER_TYPE_META,
        is_edit=False
    )


@customer_bp.route("/maintenance-reminders/<int:reminder_id>/edit", methods=["GET", "POST"], endpoint="edit_reminder")
@customer_bp.route("/reminders/<int:reminder_id>/edit", methods=["GET", "POST"])
@customer_required
def edit_reminder(reminder_id):
    """Edit an existing maintenance reminder."""
    user_id = session.get("user_id")
    customer = User.query.get_or_404(user_id)
    vehicles = Vehicle.query.filter_by(user_id=user_id).all()

    from services.reminder_service import get_reminder_by_id, update_reminder, VALID_REMINDER_TYPES, REMINDER_TYPE_META
    reminder = get_reminder_by_id(reminder_id, user_id)
    if not reminder:
        flash("Reminder not found or unauthorized access.", "danger")
        return redirect(url_for("customer.maintenance_reminders"))

    if request.method == "POST":
        vehicle_id = request.form.get("vehicle_id", type=int)
        reminder_type = request.form.get("reminder_type", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        due_date = request.form.get("due_date", "").strip()
        notes = request.form.get("notes", "").strip()

        ok, msg = update_reminder(
            reminder_id=reminder_id,
            user_id=user_id,
            vehicle_id=vehicle_id,
            reminder_type=reminder_type,
            title=title,
            description=description,
            due_date=due_date,
            notes=notes
        )

        if ok:
            flash(msg, "success")
            return redirect(url_for("customer.maintenance_reminders", vehicle_id=vehicle_id))
        else:
            flash(msg, "danger")

    return render_template(
        "customer/reminders/form.html",
        customer=customer,
        vehicles=vehicles,
        reminder=reminder,
        preselect_vehicle_id=reminder["vehicle_id"],
        preselect_type=reminder["reminder_type"],
        reminder_types=VALID_REMINDER_TYPES,
        type_meta=REMINDER_TYPE_META,
        is_edit=True
    )


@customer_bp.route("/maintenance-reminders/<int:reminder_id>/complete", methods=["POST"], endpoint="complete_reminder")
@customer_bp.route("/reminders/<int:reminder_id>/complete", methods=["POST"])
@customer_required
def complete_reminder_route(reminder_id):
    """Mark maintenance reminder as completed and optionally schedule next date."""
    user_id = session.get("user_id")
    next_due_date = request.form.get("next_due_date", "").strip()
    notes = request.form.get("notes", "").strip()

    from services.reminder_service import complete_reminder
    ok, next_id, msg = complete_reminder(
        reminder_id=reminder_id,
        user_id=user_id,
        next_due_date=next_due_date,
        completion_notes=notes
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    redirect_vehicle_id = request.args.get("vehicle_id", type=int)
    if redirect_vehicle_id:
        return redirect(url_for("customer.maintenance_reminders", vehicle_id=redirect_vehicle_id))
    return redirect(url_for("customer.maintenance_reminders"))


@customer_bp.route("/maintenance-reminders/<int:reminder_id>/delete", methods=["POST"], endpoint="delete_reminder")
@customer_bp.route("/reminders/<int:reminder_id>/delete", methods=["POST"])
@customer_required
def delete_reminder_route(reminder_id):
    """Delete a maintenance reminder."""
    user_id = session.get("user_id")
    from services.reminder_service import delete_reminder
    ok, msg = delete_reminder(reminder_id, user_id)
    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    redirect_vehicle_id = request.args.get("vehicle_id", type=int)
    if redirect_vehicle_id:
        return redirect(url_for("customer.maintenance_reminders", vehicle_id=redirect_vehicle_id))
    return redirect(url_for("customer.maintenance_reminders"))

