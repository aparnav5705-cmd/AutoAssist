"""
Workshop Controller for AutoAssist.
Provides protected routes and views for workshop administrators:
- Workshop Dashboard & Profile Management
- Mechanic Management (CRUD, Search & Filtering, Strict Workshop Isolation)
- Service Categories & Services Management (CRUD, Search & Filtering)
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort, Response
from utils.auth_decorators import workshop_required
from services.workshop_service import (
    get_workshop_by_owner,
    get_workshop_by_id,
    update_workshop_profile,
    get_workshop_dashboard_metrics,
    get_mechanics_by_workshop,
    get_mechanic_by_id,
    add_mechanic as add_mechanic_svc,
    update_mechanic as update_mechanic_svc,
    toggle_mechanic_status as toggle_mechanic_svc,
    get_all_categories,
    add_service_category,
    get_services_by_workshop,
    get_service_by_id,
    add_service as add_service_svc,
    update_service as update_service_svc,
    toggle_service_status as toggle_service_svc
)
from services.booking_service import (
    get_workshop_bookings,
    get_workshop_booking_details,
    update_workshop_booking_status,
    assign_mechanic_to_booking,
    get_workshop_mechanics_availability,
    calculate_booking_progress,
    VALID_BOOKING_STATUSES
)
from services.assistance_service import (
    get_workshop_roadside_requests,
    get_workshop_roadside_details,
    accept_roadside_request,
    assign_roadside_mechanic,
    update_roadside_status,
    VALID_ROADSIDE_STATUSES
)
from services.reminder_service import (
    get_workshop_reminders,
    get_workshop_reminder_stats
)
from services.invoice_service import (
    generate_invoice_for_booking,
    get_workshop_invoices,
    get_workshop_invoice_details,
    record_payment as record_payment_svc,
    ALLOWED_PAYMENT_METHODS,
    ALLOWED_INVOICE_STATUSES
)

from services.feedback_service import (
    get_workshop_feedback,
    get_workshop_feedback_summary
)
from database import query_db

workshop_bp = Blueprint("workshop", __name__, url_prefix="/workshop")

def get_current_workshop():
    """Helper to retrieve the current user's workshop or None."""
    user_id = session.get("user_id")
    return get_workshop_by_owner(user_id)

@workshop_bp.route("/dashboard")
@workshop_required
def dashboard():
    """Workshop administrator protected dashboard view."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found. Please contact administration.", "danger")
        return redirect(url_for("main.index"))

    metrics = get_workshop_dashboard_metrics(workshop["id"])
    try:
        metrics["roadside_count"] = query_db(
            "SELECT COUNT(*) AS c FROM roadside_assistance_requests WHERE workshop_id = ?",
            (workshop["id"],), one=True
        )["c"]
        metrics["invoices_count"] = query_db(
            "SELECT COUNT(*) AS c FROM invoices WHERE workshop_id = ?",
            (workshop["id"],), one=True
        )["c"]
    except Exception:
        metrics["roadside_count"] = 0
        metrics["invoices_count"] = 0

    reminder_stats = get_workshop_reminder_stats(workshop["id"])
    metrics["reminders_count"] = reminder_stats["total"]
    metrics["reminders_due_today"] = reminder_stats["due_today"]
    metrics["reminders_overdue"] = reminder_stats["overdue"]
    metrics["reminders_upcoming"] = reminder_stats["upcoming"]

    # Recent orders for this workshop
    recent_bookings = query_db(
        """SELECT b.*, u.name AS customer_name, v.brand, v.model AS vehicle_model, v.registration_number
           FROM bookings b
           JOIN users u ON b.user_id = u.id
           JOIN vehicles v ON b.vehicle_id = v.id
           WHERE b.workshop_id = ?
           ORDER BY b.created_at DESC LIMIT 5""",
        (workshop["id"],)
    )

    mechanics = get_mechanics_by_workshop(workshop["id"])[:4]

    return render_template(
        "workshop/dashboard.html",
        workshop=workshop,
        metrics=metrics,
        recent_bookings=recent_bookings,
        mechanics=mechanics
    )

# --- WORKSHOP PROFILE MANAGEMENT ---

@workshop_bp.route("/profile")
@workshop_required
def profile():
    """View workshop and administrator profile details."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop profile not found.", "danger")
        return redirect(url_for("workshop.dashboard"))

    user = query_db("SELECT * FROM users WHERE id = ?", (session.get("user_id"),), one=True)
    return render_template("workshop/profile.html", workshop=workshop, user=user)

@workshop_bp.route("/profile/edit", methods=["GET", "POST"])
@workshop_required
def edit_profile():
    """Edit workshop information and settings."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("workshop.dashboard"))

    user_id = session.get("user_id")

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        state = request.form.get("state", "").strip()
        pincode = request.form.get("pincode", "").strip()
        opening_time = request.form.get("opening_time", "").strip()
        closing_time = request.form.get("closing_time", "").strip()

        ok, msg = update_workshop_profile(
            workshop_id=workshop["id"],
            owner_id=user_id,
            name=name,
            description=description,
            phone=phone,
            email=email,
            address=address,
            city=city,
            state=state,
            pincode=pincode,
            opening_time=opening_time,
            closing_time=closing_time
        )

        if ok:
            flash(msg, "success")
            return redirect(url_for("workshop.profile"))
        else:
            flash(msg, "danger")
            workshop.update({
                "name": name,
                "description": description,
                "phone": phone,
                "email": email,
                "address": address,
                "city": city,
                "state": state,
                "pincode": pincode,
                "opening_time": opening_time,
                "closing_time": closing_time
            })

    return render_template("workshop/edit_profile.html", workshop=workshop)

# --- MECHANIC MANAGEMENT (CRUD & FILTERING) ---

@workshop_bp.route("/mechanics")
@workshop_required
def mechanics():
    """List mechanics belonging to this workshop with search and filtering."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    search_query = request.args.get("q", "").strip()
    employment_status = request.args.get("employment_status", "").strip()
    availability_status = request.args.get("availability_status", "").strip()

    mechanic_list = get_mechanics_by_workshop(
        workshop_id=workshop["id"],
        search_query=search_query,
        employment_status=employment_status,
        availability_status=availability_status
    )

    return render_template(
        "workshop/mechanics/list.html",
        workshop=workshop,
        mechanics=mechanic_list,
        search_query=search_query,
        employment_status=employment_status,
        availability_status=availability_status
    )

@workshop_bp.route("/mechanics/add", methods=["GET", "POST"])
@workshop_required
def add_mechanic():
    """Register a new mechanic under this workshop."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        specialization = request.form.get("specialization", "").strip()
        experience_years = request.form.get("experience_years", "0").strip()
        availability_status = request.form.get("availability_status", "available").strip()
        employment_status = request.form.get("employment_status", "active").strip()

        ok, mech_id, msg = add_mechanic_svc(
            workshop_id=workshop["id"],
            name=name,
            email=email,
            phone=phone,
            specialization=specialization,
            experience_years=experience_years,
            availability_status=availability_status,
            employment_status=employment_status
        )

        if ok:
            flash(msg, "success")
            return redirect(url_for("workshop.mechanics"))
        else:
            flash(msg, "danger")
            form_data = {
                "name": name,
                "email": email,
                "phone": phone,
                "specialization": specialization,
                "experience_years": experience_years,
                "availability_status": availability_status,
                "employment_status": employment_status
            }
            return render_template("workshop/mechanics/add.html", workshop=workshop, form_data=form_data)

    return render_template("workshop/mechanics/add.html", workshop=workshop, form_data={})

@workshop_bp.route("/mechanics/<int:mechanic_id>/edit", methods=["GET", "POST"])
@workshop_required
def edit_mechanic(mechanic_id):
    """Edit mechanic details with strict workshop ownership."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    mechanic = get_mechanic_by_id(mechanic_id, workshop["id"])
    if not mechanic:
        flash("Mechanic not found or you are not authorized to edit this technician.", "danger")
        return redirect(url_for("workshop.mechanics"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        specialization = request.form.get("specialization", "").strip()
        experience_years = request.form.get("experience_years", "0").strip()
        availability_status = request.form.get("availability_status", "available").strip()
        employment_status = request.form.get("employment_status", "active").strip()

        ok, msg = update_mechanic_svc(
            mechanic_id=mechanic_id,
            workshop_id=workshop["id"],
            name=name,
            email=email,
            phone=phone,
            specialization=specialization,
            experience_years=experience_years,
            availability_status=availability_status,
            employment_status=employment_status
        )

        if ok:
            flash(msg, "success")
            return redirect(url_for("workshop.mechanics"))
        else:
            flash(msg, "danger")
            mechanic.update({
                "name": name,
                "email": email,
                "phone": phone,
                "specialization": specialization,
                "experience_years": experience_years,
                "availability_status": availability_status,
                "employment_status": employment_status
            })

    return render_template("workshop/mechanics/edit.html", workshop=workshop, mechanic=mechanic)

@workshop_bp.route("/mechanics/<int:mechanic_id>/deactivate", methods=["POST"])
@workshop_required
def deactivate_mechanic(mechanic_id):
    """Deactivate or toggle mechanic status."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    ok, msg = toggle_mechanic_svc(mechanic_id, workshop["id"])
    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.mechanics"))

# --- SERVICE CATEGORIES & SERVICES MANAGEMENT ---

@workshop_bp.route("/categories", methods=["GET", "POST"])
@workshop_required
def categories():
    """View and manage service categories."""
    workshop = get_current_workshop()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        icon = request.form.get("icon", "wrench").strip()

        ok, cat_id, msg = add_service_category(name, description, icon)
        if ok:
            flash(msg, "success")
            return redirect(url_for("workshop.categories"))
        else:
            flash(msg, "danger")

    category_list = get_all_categories()
    return render_template("workshop/categories/list.html", workshop=workshop, categories=category_list)

@workshop_bp.route("/services")
@workshop_required
def services():
    """List workshop services with search and filtering by category and status."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    search_query = request.args.get("q", "").strip()
    category_id = request.args.get("category_id", type=int)
    active_filter = request.args.get("active", "").strip()
    vehicle_type_filter = request.args.get("vehicle_type", "").strip()

    services_list = get_services_by_workshop(
        workshop_id=workshop["id"],
        search_query=search_query,
        category_id=category_id,
        active_filter=active_filter,
        vehicle_type=vehicle_type_filter
    )
    all_categories = get_all_categories()

    return render_template(
        "workshop/services/list.html",
        workshop=workshop,
        services=services_list,
        categories=all_categories,
        search_query=search_query,
        selected_category_id=category_id,
        active_filter=active_filter,
        selected_vehicle_type=vehicle_type_filter
    )

@workshop_bp.route("/services/add", methods=["GET", "POST"])
@workshop_required
def add_service():
    """Add a new service package to this workshop."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    all_categories = get_all_categories()

    if request.method == "POST":
        category_id = request.form.get("category_id", "").strip()
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "0").strip()
        estimated_duration = request.form.get("estimated_duration", "60").strip()
        vehicle_type = request.form.get("vehicle_type", "Both").strip()
        active = 1 if request.form.get("active") in ("1", "on", "true") else 0

        ok, s_id, msg = add_service_svc(
            workshop_id=workshop["id"],
            category_id=category_id,
            name=name,
            description=description,
            price=price,
            estimated_duration=estimated_duration,
            active=active,
            vehicle_type=vehicle_type
        )

        if ok:
            flash(msg, "success")
            return redirect(url_for("workshop.services"))
        else:
            flash(msg, "danger")
            form_data = {
                "category_id": category_id,
                "vehicle_type": vehicle_type,
                "name": name,
                "description": description,
                "price": price,
                "estimated_duration": estimated_duration,
                "active": active
            }
            return render_template(
                "workshop/services/add.html",
                workshop=workshop,
                categories=all_categories,
                form_data=form_data
            )

    return render_template(
        "workshop/services/add.html",
        workshop=workshop,
        categories=all_categories,
        form_data={"active": 1, "estimated_duration": 60, "vehicle_type": "Both"}
    )

@workshop_bp.route("/services/<int:service_id>/edit", methods=["GET", "POST"])
@workshop_required
def edit_service(service_id):
    """Edit service package with workshop ownership enforcement."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    service = get_service_by_id(service_id, workshop["id"])
    if not service:
        flash("Service package not found or you are not authorized to edit it.", "danger")
        return redirect(url_for("workshop.services"))

    all_categories = get_all_categories()

    if request.method == "POST":
        category_id = request.form.get("category_id", "").strip()
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "0").strip()
        estimated_duration = request.form.get("estimated_duration", "60").strip()
        vehicle_type = request.form.get("vehicle_type", service.get("vehicle_type", "Both")).strip()
        active = 1 if request.form.get("active") in ("1", "on", "true") else 0

        ok, msg = update_service_svc(
            service_id=service_id,
            workshop_id=workshop["id"],
            category_id=category_id,
            name=name,
            description=description,
            price=price,
            estimated_duration=estimated_duration,
            active=active,
            vehicle_type=vehicle_type
        )

        if ok:
            flash(msg, "success")
            return redirect(url_for("workshop.services"))
        else:
            flash(msg, "danger")
            service.update({
                "category_id": int(category_id) if category_id.isdigit() else service["category_id"],
                "vehicle_type": vehicle_type,
                "name": name,
                "description": description,
                "price": float(price) if price.replace(".", "", 1).isdigit() else service["price"],
                "estimated_duration": int(estimated_duration) if estimated_duration.isdigit() else service["estimated_duration"],
                "active": active
            })

    return render_template(
        "workshop/services/edit.html",
        workshop=workshop,
        service=service,
        categories=all_categories
    )

@workshop_bp.route("/services/<int:service_id>/deactivate", methods=["POST"])
@workshop_required
def deactivate_service(service_id):
    """Deactivate or toggle service package availability."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    ok, msg = toggle_service_svc(service_id, workshop["id"])
    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.services"))

# --- BOOKINGS MANAGEMENT ---

@workshop_bp.route("/bookings")
@workshop_required
def bookings():
    """List service bookings for this workshop with search & status filters."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    status_filter = request.args.get("status", "").strip()
    booking_type_filter = request.args.get("type", "").strip()
    search_query = request.args.get("q", "").strip()

    bookings_list = get_workshop_bookings(
        workshop_id=workshop["id"],
        status_filter=status_filter,
        booking_type_filter=booking_type_filter,
        search_query=search_query
    )

    return render_template(
        "workshop/bookings/list.html",
        workshop=workshop,
        bookings=bookings_list,
        selected_status=status_filter,
        selected_type=booking_type_filter,
        search_query=search_query
    )

@workshop_bp.route("/bookings/<int:booking_id>")
@workshop_required
def booking_details(booking_id):
    """View booking details with customer, vehicle, requested services and mechanic roster with live availability."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    booking = get_workshop_booking_details(booking_id, workshop["id"])
    if not booking:
        flash("Booking not found or you are not authorized to view this booking.", "danger")
        return redirect(url_for("workshop.bookings"))

    # Active mechanics with live availability indicators
    mechanics_list = get_workshop_mechanics_availability(workshop["id"], current_booking_id=booking_id)

    return render_template(
        "workshop/bookings/details.html",
        workshop=workshop,
        booking=booking,
        mechanics=mechanics_list,
        statuses=VALID_BOOKING_STATUSES
    )

@workshop_bp.route("/bookings/<int:booking_id>/assign", methods=["POST"])
@workshop_bp.route("/bookings/<int:booking_id>/assign-mechanic", methods=["POST"])
@workshop_required
def assign_mechanic_route(booking_id):
    """Dedicated endpoint to assign or reassign certified technician to booking."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    mechanic_id = request.form.get("mechanic_id", type=int)
    notes = request.form.get("notes", "").strip()
    estimated_completion_time = request.form.get("estimated_completion_time", "").strip()

    if not mechanic_id:
        flash("Please select a technician to assign.", "warning")
        return redirect(url_for("workshop.booking_details", booking_id=booking_id))

    ok, msg = assign_mechanic_to_booking(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        mechanic_id=mechanic_id,
        changed_by_user_id=session.get("user_id"),
        notes=notes,
        estimated_completion_time=estimated_completion_time
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.booking_details", booking_id=booking_id))

@workshop_bp.route("/bookings/<int:booking_id>/update-status", methods=["POST"])
@workshop_required
def update_booking_status_route(booking_id):
    """Update booking lifecycle status, assign technician, or record completion."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    new_status = request.form.get("status", "").strip()
    assigned_mechanic_id = request.form.get("mechanic_id")
    final_amount = request.form.get("final_amount")
    estimated_completion_time = request.form.get("estimated_completion_time", "").strip()
    notes = request.form.get("notes", "").strip()

    ok, msg = update_workshop_booking_status(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        new_status=new_status,
        changed_by_user_id=session.get("user_id"),
        notes=notes,
        assigned_mechanic_id=assigned_mechanic_id,
        final_amount=final_amount,
        estimated_completion_time=estimated_completion_time
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.booking_details", booking_id=booking_id))

@workshop_bp.route("/bookings/<int:booking_id>/confirm", methods=["POST"])
@workshop_required
def confirm_booking(booking_id):
    """Shortcut: accept and confirm a pending booking."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    assigned_mechanic_id = request.form.get("mechanic_id")
    notes = request.form.get("notes", "Booking confirmed by workshop").strip()

    ok, msg = update_workshop_booking_status(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        new_status="confirmed",
        changed_by_user_id=session.get("user_id"),
        notes=notes,
        assigned_mechanic_id=assigned_mechanic_id
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.booking_details", booking_id=booking_id))

@workshop_bp.route("/bookings/<int:booking_id>/reject", methods=["POST"])
@workshop_required
def reject_booking(booking_id):
    """Shortcut: reject a booking with reason."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    reason = request.form.get("reason", "Workshop is unable to accommodate this appointment slot.").strip()

    ok, msg = update_workshop_booking_status(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        new_status="rejected",
        changed_by_user_id=session.get("user_id"),
        notes=f"Rejected: {reason}"
    )

    if ok:
        flash(msg, "warning")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.booking_details", booking_id=booking_id))


@workshop_bp.route("/bookings/<int:booking_id>/approve", methods=["POST"])
@workshop_required
def approve_booking_review(booking_id):
    """Workshop admin approves completed service job and marks ready for pickup."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    review_notes = request.form.get("notes", "").strip() or "Service approved by workshop manager."

    ok, msg = update_workshop_booking_status(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        new_status="ready_for_pickup",
        changed_by_user_id=session.get("user_id"),
        notes=review_notes
    )

    if ok:
        flash("Service approved! Status updated to 'Ready for Pickup'.", "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.booking_details", booking_id=booking_id))


@workshop_bp.route("/bookings/<int:booking_id>/return", methods=["POST"])
@workshop_required
def return_booking_to_mechanic(booking_id):
    """Workshop admin returns completed service job to mechanic for further work."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    review_notes = request.form.get("notes", "").strip() or "Returned to technician for additional inspection/work."

    from models.models import Booking
    booking_obj = Booking.query.get(booking_id)
    if booking_obj:
        booking_obj.review_notes = review_notes
        db.session.commit()

    ok, msg = update_workshop_booking_status(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        new_status="in_progress",
        changed_by_user_id=session.get("user_id"),
        notes=f"Returned to mechanic: {review_notes}"
    )

    if ok:
        flash("Job returned to technician with review notes. Status set back to 'In Progress'.", "warning")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.booking_details", booking_id=booking_id))


@workshop_bp.route("/bookings/<int:booking_id>/close", methods=["POST"])
@workshop_required
def close_booking(booking_id):
    """Workshop admin closes booking after customer handover."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop not found.", "danger")
        return redirect(url_for("main.index"))

    notes = request.form.get("notes", "").strip() or "Vehicle handed over to customer. Booking closed."

    ok, msg = update_workshop_booking_status(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        new_status="closed",
        changed_by_user_id=session.get("user_id"),
        notes=notes
    )

    if ok:
        flash("Booking closed and handover completed.", "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.booking_details", booking_id=booking_id))

# --- MAINTENANCE REMINDERS ROUTES ---

@workshop_bp.route("/maintenance-reminders")
@workshop_bp.route("/reminders", endpoint="reminders_list")
@workshop_required
def reminders_list():
    """List maintenance reminders for customer vehicles linked to this workshop or platform."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    status_filter = request.args.get("status", "").strip().lower()
    reminders = get_workshop_reminders(workshop["id"], status_filter=status_filter if status_filter else None)
    stats = get_workshop_reminder_stats(workshop["id"])

    return render_template(
        "workshop/reminders/list.html",
        workshop=workshop,
        reminders=reminders,
        stats=stats,
        current_status=status_filter
    )

# --- ROADSIDE ASSISTANCE MANAGEMENT ROUTES ---

@workshop_bp.route("/roadside")
@workshop_required
def roadside_list():
    """List all emergency roadside assistance requests for this workshop."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    status_filter = request.args.get("status", "").strip()
    requests_list = get_workshop_roadside_requests(workshop["id"], status_filter)
    return render_template(
        "workshop/roadside/list.html",
        workshop=workshop,
        requests=requests_list,
        current_status=status_filter,
        valid_statuses=VALID_ROADSIDE_STATUSES
    )

@workshop_bp.route("/roadside/<int:request_id>")
@workshop_required
def roadside_details(request_id):
    """View roadside request details and dispatch/status management."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    req_details = get_workshop_roadside_details(request_id, workshop["id"])
    if not req_details:
        flash("Roadside assistance request not found or unauthorized.", "danger")
        return redirect(url_for("workshop.roadside_list"))

    # Active mechanics for dispatch
    available_mechanics = get_workshop_mechanics_availability(workshop["id"])

    return render_template(
        "workshop/roadside/details.html",
        workshop=workshop,
        req=req_details,
        mechanics=available_mechanics,
        valid_statuses=VALID_ROADSIDE_STATUSES
    )

@workshop_bp.route("/roadside/<int:request_id>/accept", methods=["POST"])
@workshop_required
def accept_roadside(request_id):
    """One-click accept incoming emergency roadside request."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    notes = request.form.get("notes", "Roadside assistance accepted by workshop.").strip()
    ok, msg = accept_roadside_request(
        request_id=request_id,
        workshop_id=workshop["id"],
        changed_by_user_id=session.get("user_id"),
        notes=notes
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.roadside_details", request_id=request_id))

@workshop_bp.route("/roadside/<int:request_id>/assign-mechanic", methods=["POST"])
@workshop_required
def assign_mechanic_roadside(request_id):
    """Assign available mechanic to emergency roadside dispatch."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    mechanic_id = request.form.get("mechanic_id")
    eta = request.form.get("estimated_arrival_time", "").strip()
    notes = request.form.get("notes", "").strip()

    try:
        m_id = int(mechanic_id)
    except (ValueError, TypeError):
        flash("Please select a valid certified technician.", "danger")
        return redirect(url_for("workshop.roadside_details", request_id=request_id))

    ok, msg = assign_roadside_mechanic(
        request_id=request_id,
        workshop_id=workshop["id"],
        mechanic_id=m_id,
        changed_by_user_id=session.get("user_id"),
        estimated_arrival_time=eta,
        notes=notes
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.roadside_details", request_id=request_id))

@workshop_bp.route("/roadside/<int:request_id>/update-status", methods=["POST"])
@workshop_required
def update_roadside_status_route(request_id):
    """Update roadside assistance lifecycle status."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    new_status = request.form.get("status", "").strip()
    notes = request.form.get("notes", "").strip()
    eta = request.form.get("estimated_arrival_time", "").strip()

    ok, msg = update_roadside_status(
        request_id=request_id,
        workshop_id=workshop["id"],
        new_status=new_status,
        changed_by_user_id=session.get("user_id"),
        notes=notes,
        estimated_arrival_time=eta
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.roadside_details", request_id=request_id))

# --- INVOICE & BILLING MANAGEMENT ROUTES ---

@workshop_bp.route("/invoices")
@workshop_required
def invoices_list():
    """List all invoices issued by this workshop."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    status_filter = request.args.get("status", "").strip()
    inv_list = get_workshop_invoices(workshop["id"], status_filter)
    return render_template(
        "workshop/invoices/list.html",
        workshop=workshop,
        invoices=inv_list,
        current_status=status_filter,
        valid_statuses=ALLOWED_INVOICE_STATUSES
    )

@workshop_bp.route("/invoices/<int:invoice_id>")
@workshop_required
def invoice_details(invoice_id):
    """View invoice details, itemized breakdown, and record payments."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    inv = get_workshop_invoice_details(invoice_id, workshop["id"])
    if not inv:
        flash("Invoice record not found or unauthorized.", "danger")
        return redirect(url_for("workshop.invoices_list"))

    return render_template(
        "workshop/invoices/details.html",
        workshop=workshop,
        invoice=inv,
        payment_methods=ALLOWED_PAYMENT_METHODS
    )

@workshop_bp.route("/invoices/<int:invoice_id>/print")
@workshop_required
def invoice_print(invoice_id):
    """Printable invoice receipt view for workshop."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    inv = get_workshop_invoice_details(invoice_id, workshop["id"])
    if not inv:
        flash("Invoice not found or unauthorized.", "danger")
        return redirect(url_for("workshop.invoices_list"))

    return render_template("workshop/invoices/print.html", invoice=inv)

@workshop_bp.route("/bookings/<int:booking_id>/generate-invoice", methods=["POST"])
@workshop_required
def generate_invoice(booking_id):
    """Workshop administrator generates invoice for a booking."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    tax_rate = request.form.get("tax_rate", "10.0")
    discount = request.form.get("discount", "0.0")
    due_date = request.form.get("due_date", "").strip()

    try:
        t_rate = float(tax_rate)
        disc = float(discount)
    except (ValueError, TypeError):
        t_rate = 10.0
        disc = 0.0

    ok, inv_id, msg = generate_invoice_for_booking(
        booking_id=booking_id,
        workshop_id=workshop["id"],
        tax_rate_percent=t_rate,
        discount_amount=disc,
        due_date=due_date
    )

    if ok:
        flash(msg, "success")
        return redirect(url_for("workshop.invoice_details", invoice_id=inv_id))
    else:
        flash(msg, "danger")
        return redirect(url_for("workshop.booking_details", booking_id=booking_id))

@workshop_bp.route("/invoices/<int:invoice_id>/record-payment", methods=["POST"])
@workshop_required
def record_payment_route(invoice_id):
    """Workshop administrator records a customer payment received."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    inv = get_workshop_invoice_details(invoice_id, workshop["id"])
    if not inv:
        flash("Invoice not found or unauthorized.", "danger")
        return redirect(url_for("workshop.invoices_list"))

    amount = request.form.get("amount")
    payment_method = request.form.get("payment_method", "cash").strip()
    transaction_id = request.form.get("transaction_id", "").strip()

    ok, pay_id, msg = record_payment_svc(
        invoice_id=invoice_id,
        amount=amount,
        payment_method=payment_method,
        recorded_by_user_id=session.get("user_id"),
        transaction_id=transaction_id,
        payment_status="completed"
    )

    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.invoice_details", invoice_id=invoice_id))


@workshop_bp.route("/invoices/<int:invoice_id>/send-receipt", methods=["POST"])
@workshop_required
def send_paid_receipt(invoice_id):
    """Workshop administrator generates and dispatches official paid invoice/bill receipt to customer."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    from services.invoice_service import send_paid_receipt_to_customer
    ok, msg = send_paid_receipt_to_customer(invoice_id=invoice_id, workshop_id=workshop["id"])
    if ok:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("workshop.invoice_details", invoice_id=invoice_id))



# --- CUSTOMER FEEDBACK & REVIEWS ---

@workshop_bp.route("/feedback")
@workshop_required
def feedback_list():
    """View customer ratings and reviews strictly scoped to this workshop."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    min_rating = request.args.get("min_rating", type=int)
    reviews = get_workshop_feedback(workshop["id"], min_rating=min_rating)
    summary = get_workshop_feedback_summary(workshop["id"])

    return render_template(
        "workshop/feedback/list.html",
        workshop=workshop,
        reviews=reviews,
        summary=summary,
        selected_min_rating=min_rating
    )


# --- WORKSHOP ANALYTICS & REPORTS ---

@workshop_bp.route("/analytics", endpoint="analytics")
@workshop_required
def analytics():
    """Workshop business performance metrics, revenue charts, and service analytics."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    period = request.args.get("period", "monthly").strip().lower()
    from services.analytics_service import get_workshop_analytics
    analytics_data = get_workshop_analytics(workshop["id"], period=period)

    return render_template(
        "workshop/analytics/index.html",
        workshop=workshop,
        analytics=analytics_data,
        period=period
    )


@workshop_bp.route("/analytics/export", endpoint="export_report")
@workshop_required
def export_report():
    """Download comprehensive workshop performance CSV report."""
    workshop = get_current_workshop()
    if not workshop:
        flash("Workshop record not found.", "danger")
        return redirect(url_for("main.index"))

    period = request.args.get("period", "monthly").strip().lower()
    from services.analytics_service import generate_workshop_report_csv
    csv_data = generate_workshop_report_csv(workshop, period=period)

    from datetime import datetime
    clean_ws_name = "".join(c for c in workshop.get("name", "Workshop") if c.isalnum() or c in (" ", "_", "-")).replace(" ", "_")
    filename = f"AutoAssist_{clean_ws_name}_Performance_{period}_{datetime.now().strftime('%Y%m%d')}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "text/csv; charset=utf-8"
        }
    )
