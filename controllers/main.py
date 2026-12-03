"""
Main Public Controller for AutoAssist using SQLAlchemy ORM.
Renders Homepage and Public Services Discovery.
"""

from flask import Blueprint, render_template, request, jsonify
from models.models import User, Vehicle, Service, Booking

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def index():
    """Homepage route for AutoAssist — Smart Vehicle Care Platform."""
    stats = {}
    featured_services = []

    try:
        from database import query_db
        workshops_count = query_db("SELECT COUNT(*) AS c FROM workshops WHERE approval_status = 'approved' AND active_status = 'active'", one=True)["c"]
        completed_count = Booking.query.filter_by(status="Completed").count()
        active_services_count = Service.query.filter_by(is_active=True).count()

        stats = {
            "workshops": workshops_count,
            "services": active_services_count,
            "completed_services": completed_count
        }

        featured_services = Service.query.filter_by(is_active=True).limit(6).all()
    except Exception as e:
        stats = {
            "workshops": 0, "services": 0, "completed_services": 0,
            "error": str(e)
        }

    return render_template(
        "index.html",
        stats=stats,
        featured_services=featured_services
    )

@main_bp.route("/services")
def services():
    """Public service catalog & discovery page with Car / Two-Wheeler filtering."""
    search_query = request.args.get("q", "").strip()
    selected_vehicle_type = request.args.get("vehicle_type", "").strip()

    query = Service.query.filter_by(is_active=True)
    if selected_vehicle_type in ("Car", "Two-Wheeler"):
        query = query.filter(
            (Service.vehicle_type == selected_vehicle_type) | (Service.vehicle_type == "Both")
        )
    if search_query:
        query = query.filter(
            Service.name.ilike(f"%{search_query}%") | Service.description.ilike(f"%{search_query}%")
        )

    services_list = query.order_by(Service.id.asc()).all()

    return render_template(
        "services.html",
        services=services_list,
        search_query=search_query,
        selected_vehicle_type=selected_vehicle_type
    )

@main_bp.route("/health")
def health():
    """Health check route returning DB status and table metrics."""
    try:
        from database import query_db, get_db
        conn = get_db()
        fk_status = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        fk_str = "ENABLED" if fk_status == 1 else "DISABLED"

        tables = query_db(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
        total_tables = len(tables)

        return jsonify({
            "status": "healthy",
            "foreign_keys": fk_str,
            "total_tables": total_tables
        }), 200
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 500
