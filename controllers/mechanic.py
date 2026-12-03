"""
Mechanic Controller for AutoAssist.
Provides protected management views and status workflow actions for mechanics:
- Mechanic Dashboard (assigned jobs overview, KPIs)
- My Jobs list & Service History
- Job details & service entry (Start Service, Save Progress, Mark Service Completed)
- Profile view
"""

from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from extensions import db
from models.models import User, Vehicle, Service, Booking, Mechanic, Workshop
from utils.auth_decorators import mechanic_required
from database import query_db, execute_db

mechanic_bp = Blueprint("mechanic", __name__, url_prefix="/mechanic")


def get_current_mechanic():
    """Retrieve User and Mechanic records for logged-in mechanic."""
    user_id = session.get("user_id")
    if not user_id:
        return None, None, []
    user = User.query.get(user_id)
    mech = Mechanic.query.filter_by(user_id=user_id).first()
    mech_ids = [user_id]
    if mech:
        mech_ids.append(mech.id)
    return user, mech, mech_ids


@mechanic_bp.route("/dashboard")
@mechanic_required
def dashboard():
    """Mechanic dashboard displaying summary KPIs and assigned jobs."""
    user, mechanic, mech_ids = get_current_mechanic()
    if not user:
        flash("User session not found.", "danger")
        return redirect(url_for("auth.login"))

    # Fetch assigned bookings for this mechanic
    assigned_bookings = Booking.query.filter(Booking.assigned_mechanic_id.in_(mech_ids)).order_by(Booking.id.desc()).all()

    active_jobs = [b for b in assigned_bookings if (b.status or "").lower() in ("assigned", "in_progress", "in progress")]
    pending_jobs = [b for b in assigned_bookings if (b.status or "").lower() in ("assigned", "pending")]
    completed_jobs = [b for b in assigned_bookings if (b.status or "").lower() in ("completed", "ready_for_pickup", "ready_for_delivery", "closed")]

    return render_template(
        "mechanic/dashboard.html",
        mechanic=mechanic or user,
        user=user,
        assigned_jobs=assigned_bookings,
        active_jobs=active_jobs,
        pending_jobs=pending_jobs,
        completed_jobs=completed_jobs,
        active_count=len(active_jobs),
        pending_count=len(pending_jobs),
        completed_count=len(completed_jobs)
    )


@mechanic_bp.route("/jobs")
@mechanic_bp.route("/my-jobs")
@mechanic_required
def jobs():
    """View list of all jobs assigned to logged-in mechanic."""
    user, mechanic, mech_ids = get_current_mechanic()
    status_filter = request.args.get("status", "").strip().lower()

    query = Booking.query.filter(Booking.assigned_mechanic_id.in_(mech_ids))
    if status_filter:
        query = query.filter(db.func.lower(Booking.status) == status_filter)

    assigned_jobs = query.order_by(Booking.id.desc()).all()

    return render_template(
        "mechanic/jobs.html",
        mechanic=mechanic or user,
        user=user,
        jobs=assigned_jobs,
        selected_status=status_filter
    )


@mechanic_bp.route("/history")
@mechanic_required
def history():
    """View completed service history for logged-in mechanic."""
    user, mechanic, mech_ids = get_current_mechanic()
    completed_jobs = Booking.query.filter(
        Booking.assigned_mechanic_id.in_(mech_ids),
        db.func.lower(Booking.status).in_(["completed", "ready_for_pickup", "ready_for_delivery", "closed"])
    ).order_by(Booking.id.desc()).all()

    return render_template(
        "mechanic/history.html",
        mechanic=mechanic or user,
        user=user,
        jobs=completed_jobs
    )


@mechanic_bp.route("/profile")
@mechanic_required
def profile():
    """View mechanic profile details."""
    user, mechanic, mech_ids = get_current_mechanic()
    workshop = Workshop.query.get(mechanic.workshop_id) if mechanic and mechanic.workshop_id else None
    return render_template(
        "mechanic/profile.html",
        user=user,
        mechanic=mechanic,
        workshop=workshop
    )


@mechanic_bp.route("/jobs/<int:booking_id>")
@mechanic_bp.route("/bookings/<int:booking_id>")
@mechanic_required
def job_details(booking_id):
    """View job details for assigned mechanic with security enforcement."""
    user, mechanic, mech_ids = get_current_mechanic()
    booking = Booking.query.get_or_404(booking_id)

    # Security check: Mechanic can view ONLY jobs assigned to them
    if booking.assigned_mechanic_id not in mech_ids:
        flash("Security Error: You are not authorized to view this job.", "danger")
        return redirect(url_for("mechanic.dashboard")), 403

    return render_template(
        "mechanic/job_details.html",
        user=user,
        mechanic=mechanic or user,
        booking=booking
    )


@mechanic_bp.route("/jobs/<int:booking_id>/start", methods=["POST"])
@mechanic_bp.route("/bookings/<int:booking_id>/start", methods=["POST"])
@mechanic_required
def start_job(booking_id):
    """Transition assigned booking to 'in_progress' and record start time."""
    user, mechanic, mech_ids = get_current_mechanic()
    booking = Booking.query.get_or_404(booking_id)

    if booking.assigned_mechanic_id not in mech_ids:
        flash("Security Error: You are not authorized to update this job.", "danger")
        return redirect(url_for("mechanic.dashboard")), 403

    if (booking.status or "").lower() not in ("assigned", "pending", "confirmed"):
        flash(f"Cannot start service for job in status '{booking.status}'.", "warning")
        return redirect(url_for("mechanic.job_details", booking_id=booking_id))

    booking.status = "in_progress"
    booking.service_start_time = datetime.utcnow()
    db.session.commit()

    # Log in status history
    execute_db(
        """INSERT INTO service_status_history (booking_id, status, changed_by_user_id, notes)
           VALUES (?, 'in_progress', ?, 'Mechanic started vehicle service execution')""",
        (booking_id, user.id)
    )

    flash("Service started! Status changed to 'In Progress'.", "success")
    return redirect(url_for("mechanic.job_details", booking_id=booking_id))


@mechanic_bp.route("/jobs/<int:booking_id>/save-progress", methods=["POST"])
@mechanic_required
def save_progress(booking_id):
    """Save mechanic's inspection findings, work performed, and notes while work is in progress."""
    user, mechanic, mech_ids = get_current_mechanic()
    booking = Booking.query.get_or_404(booking_id)

    if booking.assigned_mechanic_id not in mech_ids:
        flash("Security Error: You are not authorized to update this job.", "danger")
        return redirect(url_for("mechanic.dashboard")), 403

    inspection_findings = request.form.get("inspection_findings", "").strip()
    work_performed = request.form.get("work_performed", "").strip()
    mechanic_notes = request.form.get("mechanic_notes", "").strip()

    booking.inspection_findings = inspection_findings
    booking.work_performed = work_performed
    booking.mechanic_notes = mechanic_notes
    db.session.commit()

    flash("Service progress and findings saved successfully.", "success")
    return redirect(url_for("mechanic.job_details", booking_id=booking_id))


@mechanic_bp.route("/jobs/<int:booking_id>/complete", methods=["POST"])
@mechanic_bp.route("/bookings/<int:booking_id>/complete", methods=["POST"])
@mechanic_required
def complete_job(booking_id):
    """Mark service completed and submit for workshop manager review."""
    user, mechanic, mech_ids = get_current_mechanic()
    booking = Booking.query.get_or_404(booking_id)

    if booking.assigned_mechanic_id not in mech_ids:
        flash("Security Error: You are not authorized to update this job.", "danger")
        return redirect(url_for("mechanic.dashboard")), 403

    if (booking.status or "").lower() not in ("in_progress", "in progress"):
        flash("Job must be marked 'In Progress' before completing.", "warning")
        return redirect(url_for("mechanic.job_details", booking_id=booking_id))

    inspection_findings = request.form.get("inspection_findings", "").strip() or booking.inspection_findings
    work_performed = request.form.get("work_performed", "").strip() or booking.work_performed
    mechanic_notes = request.form.get("mechanic_notes", "").strip() or booking.mechanic_notes

    booking.inspection_findings = inspection_findings
    booking.work_performed = work_performed
    booking.mechanic_notes = mechanic_notes
    booking.status = "completed"
    booking.completion_time = datetime.utcnow()

    if booking.service and not booking.final_amount:
        booking.final_amount = booking.service.price

    db.session.commit()

    # Log status history
    execute_db(
        """INSERT INTO service_status_history (booking_id, status, changed_by_user_id, notes)
           VALUES (?, 'completed', ?, 'Service marked completed by technician. Awaiting workshop manager review.')""",
        (booking_id, user.id)
    )

    flash("Service marked completed! Work submitted for Workshop Review.", "success")
    return redirect(url_for("mechanic.job_details", booking_id=booking_id))
