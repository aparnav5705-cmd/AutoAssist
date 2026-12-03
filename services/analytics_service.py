"""
Workshop Analytics and Reporting Service for AutoAssist.
Computes real-time KPI metrics, revenue breakdowns, service distributions,
mechanic performance metrics, and CSV reporting exports.
"""

import io
import csv
from datetime import datetime, date, timedelta
from database import query_db

def get_workshop_analytics(workshop_id: int, period: str = "monthly") -> dict:
    """
    Computes aggregated performance and business intelligence metrics
    for the specified workshop.
    """
    period = (period or "monthly").lower().strip()

    # 1. Date window filtering
    now = datetime.now()
    if period == "weekly":
        start_date = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        period_label = "Last 7 Days"
    elif period == "yearly":
        start_date = (now - timedelta(days=365)).strftime("%Y-%m-%d")
        period_label = "Last 12 Months"
    else:  # monthly default
        start_date = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        period_label = "Last 30 Days"

    # 2. Revenue & Financial Overview from Invoices
    rev_row = query_db(
        """SELECT 
               COALESCE(SUM(grand_total), 0.0) AS total_revenue,
               COALESCE(SUM(CASE WHEN status = 'paid' THEN grand_total ELSE 0.0 END), 0.0) AS paid_revenue,
               COALESCE(SUM(CASE WHEN status != 'paid' THEN grand_total ELSE 0.0 END), 0.0) AS pending_revenue,
               COUNT(*) AS total_invoices,
               COALESCE(SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END), 0) AS paid_count
           FROM invoices 
           WHERE workshop_id = ? AND issued_at >= ?""",
        (workshop_id, start_date), one=True
    )

    total_revenue = float(rev_row["paid_revenue"]) if rev_row else 0.0
    pending_revenue = float(rev_row["pending_revenue"]) if rev_row else 0.0
    invoices_count = int(rev_row["total_invoices"]) if rev_row else 0

    # 3. Bookings Performance Overview
    bookings_row = query_db(
        """SELECT 
               COUNT(*) AS total_bookings,
               COALESCE(SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END), 0) AS completed_bookings,
               COALESCE(SUM(CASE WHEN status IN ('pending', 'confirmed', 'assigned', 'in_progress', 'ready_for_delivery') THEN 1 ELSE 0 END), 0) AS active_bookings,
               COALESCE(SUM(CASE WHEN status IN ('cancelled', 'rejected') THEN 1 ELSE 0 END), 0) AS cancelled_bookings
           FROM bookings 
           WHERE workshop_id = ? AND created_at >= ?""",
        (workshop_id, start_date), one=True
    )

    total_bookings = int(bookings_row["total_bookings"]) if bookings_row else 0
    completed_bookings = int(bookings_row["completed_bookings"]) if bookings_row else 0
    active_bookings = int(bookings_row["active_bookings"]) if bookings_row else 0
    cancelled_bookings = int(bookings_row["cancelled_bookings"]) if bookings_row else 0

    avg_order_value = round(total_revenue / completed_bookings, 2) if completed_bookings > 0 else 0.0
    completion_rate = round((completed_bookings / total_bookings) * 100, 1) if total_bookings > 0 else 100.0

    # 4. Rating & Reviews
    rating_row = query_db(
        """SELECT AVG(rating) AS avg_r, COUNT(*) AS count 
           FROM feedback 
           WHERE workshop_id = ?""",
        (workshop_id,), one=True
    )
    avg_rating = round(rating_row["avg_r"], 1) if rating_row and rating_row["avg_r"] else 5.0
    total_reviews = int(rating_row["count"]) if rating_row else 0

    # 5. Top Requested Services
    top_services_rows = query_db(
        """SELECT 
               s.name AS service_name,
               sc.name AS category_name,
               s.price,
               COUNT(b.id) AS bookings_count,
               COALESCE(SUM(CASE WHEN b.status = 'completed' THEN b.final_amount ELSE s.price END), 0.0) AS estimated_revenue
           FROM services s
           LEFT JOIN service_categories sc ON s.category_id = sc.id
           LEFT JOIN bookings b ON b.service_id = s.id AND b.workshop_id = s.workshop_id AND b.created_at >= ?
           WHERE s.workshop_id = ?
           GROUP BY s.id
           ORDER BY bookings_count DESC, s.name ASC
           LIMIT 6""",
        (start_date, workshop_id)
    )
    top_services = [dict(r) for r in top_services_rows]

    # 6. Mechanic Productivity & Utilization
    mechanics_rows = query_db(
        """SELECT 
               m.id,
               m.name,
               m.specialization,
               m.availability_status,
               COUNT(ma.id) AS total_assigned_jobs,
               COALESCE(SUM(CASE WHEN ma.status = 'completed' THEN 1 ELSE 0 END), 0) AS completed_jobs,
               COALESCE(SUM(CASE WHEN ma.status IN ('assigned', 'working') THEN 1 ELSE 0 END), 0) AS active_jobs
           FROM mechanics m
           LEFT JOIN mechanic_assignments ma ON ma.mechanic_id = m.id AND ma.assigned_at >= ?
           WHERE m.workshop_id = ? AND m.employment_status NOT IN ('inactive', 'terminated')
           GROUP BY m.id
           ORDER BY completed_jobs DESC, m.name ASC""",
        (start_date, workshop_id)
    )
    mechanics_performance = [dict(r) for r in mechanics_rows]

    # 7. Roadside Assistance & Maintenance Reminders Stats
    try:
        roadside_row = query_db(
            "SELECT COUNT(*) AS c FROM roadside_assistance_requests WHERE workshop_id = ?",
            (workshop_id,), one=True
        )
        roadside_count = roadside_row["c"] if roadside_row else 0
    except Exception:
        roadside_count = 0

    try:
        from services.reminder_service import get_workshop_reminder_stats
        reminder_stats = get_workshop_reminder_stats(workshop_id)
        reminders_total = reminder_stats.get("total", 0)
        reminders_overdue = reminder_stats.get("overdue", 0)
    except Exception:
        reminders_total = 0
        reminders_overdue = 0

    # 8. Monthly Revenue Distribution (Last 6 Months Continuous Timeline)
    revenue_trend = []
    try:
        months_dict = {}
        for i in range(5, -1, -1):
            m_date = now - timedelta(days=i * 30)
            key = m_date.strftime("%Y-%m")
            label = m_date.strftime("%b %Y")
            months_dict[key] = {
                "month_key": key,
                "month_label": label,
                "paid_sum": 0.0,
                "count_invoices": 0
            }

        trend_rows = query_db(
            """SELECT 
                   strftime('%Y-%m', issued_at) AS month_key,
                   COALESCE(SUM(CASE WHEN status = 'paid' THEN grand_total ELSE 0.0 END), 0.0) AS paid_sum,
                   COUNT(*) AS count_invoices
               FROM invoices
               WHERE workshop_id = ? AND issued_at >= date('now', '-6 months')
               GROUP BY strftime('%Y-%m', issued_at)
               ORDER BY month_key ASC""",
            (workshop_id,)
        )
        for r in trend_rows:
            mk = r["month_key"]
            if mk in months_dict:
                months_dict[mk]["paid_sum"] = round(float(r["paid_sum"]), 2)
                months_dict[mk]["count_invoices"] = int(r["count_invoices"])
            else:
                months_dict[mk] = {
                    "month_key": mk,
                    "month_label": mk,
                    "paid_sum": round(float(r["paid_sum"]), 2),
                    "count_invoices": int(r["count_invoices"])
                }

        revenue_trend = list(months_dict.values())
    except Exception:
        revenue_trend = []

    # 9. Service Category Distribution
    category_distribution = []
    try:
        cat_rows = query_db(
            """SELECT 
                   COALESCE(sc.name, 'General Service') AS category_name,
                   COUNT(b.id) AS bookings_count,
                   COALESCE(SUM(CASE WHEN b.final_amount > 0 THEN b.final_amount ELSE s.price END), 0.0) AS estimated_rev
               FROM bookings b
               LEFT JOIN services s ON b.service_id = s.id
               LEFT JOIN service_categories sc ON s.category_id = sc.id
               WHERE b.workshop_id = ?
               GROUP BY sc.name
               ORDER BY bookings_count DESC""",
            (workshop_id,)
        )
        category_distribution = [
            {
                "category_name": r["category_name"],
                "bookings_count": int(r["bookings_count"]),
                "estimated_rev": round(float(r["estimated_rev"] or 0.0), 2)
            }
            for r in cat_rows
        ]
    except Exception:
        category_distribution = []

    return {
        "period": period,
        "period_label": period_label,
        "total_revenue": total_revenue,
        "pending_revenue": pending_revenue,
        "total_invoices": invoices_count,
        "total_bookings": total_bookings,
        "completed_bookings": completed_bookings,
        "active_bookings": active_bookings,
        "cancelled_bookings": cancelled_bookings,
        "avg_order_value": avg_order_value,
        "completion_rate": completion_rate,
        "avg_rating": avg_rating,
        "total_reviews": total_reviews,
        "top_services": top_services,
        "mechanics_performance": mechanics_performance,
        "roadside_count": roadside_count,
        "reminders_total": reminders_total,
        "reminders_overdue": reminders_overdue,
        "revenue_trend": revenue_trend,
        "category_distribution": category_distribution
    }

def generate_workshop_report_csv(workshop: dict, period: str = "monthly") -> str:
    """
    Generates a professional CSV export string representing the workshop's
    operational and financial performance report.
    """
    workshop_id = workshop["id"]
    data = get_workshop_analytics(workshop_id, period=period)

    output = io.StringIO()
    writer = csv.writer(output)

    # Header section
    writer.writerow(["AUTOASSIST - WORKSHOP PERFORMANCE REPORT"])
    writer.writerow(["Workshop Name", workshop.get("name", "Workshop")])
    writer.writerow(["Workshop Email", workshop.get("email", "")])
    writer.writerow(["Workshop Phone", workshop.get("phone", "")])
    writer.writerow(["Reporting Period", data["period_label"]])
    writer.writerow(["Generated At", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow([])

    # Executive Summary KPIs
    writer.writerow(["EXECUTIVE SUMMARY", "VALUE"])
    writer.writerow(["Settled Revenue (₹)", f"{data['total_revenue']:.2f}"])
    writer.writerow(["Pending Invoices Balance (₹)", f"{data['pending_revenue']:.2f}"])
    writer.writerow(["Total Service Bookings", data["total_bookings"]])
    writer.writerow(["Completed Bookings", data["completed_bookings"]])
    writer.writerow(["Active In-Progress Bookings", data["active_bookings"]])
    writer.writerow(["Cancelled/Rejected Bookings", data["cancelled_bookings"]])
    writer.writerow(["Service Completion Rate", f"{data['completion_rate']}%"])
    writer.writerow(["Average Booking Value (₹)", f"{data['avg_order_value']:.2f}"])
    writer.writerow(["Customer Rating", f"{data['avg_rating']} / 5.0 ({data['total_reviews']} reviews)"])
    writer.writerow([])

    # Top Service Packages Breakdown
    writer.writerow(["TOP SERVICE PACKAGES", "CATEGORY", "BASE PRICE (₹)", "BOOKINGS COUNT", "ESTIMATED REVENUE (₹)"])
    for svc in data["top_services"]:
        writer.writerow([
            svc.get("service_name", ""),
            svc.get("category_name", "General"),
            f"{svc.get('price', 0):.2f}",
            svc.get("bookings_count", 0),
            f"{svc.get('estimated_revenue', 0):.2f}"
        ])
    writer.writerow([])

    # Technician / Mechanic Workload
    writer.writerow(["TECHNICIAN PERFORMANCE", "SPECIALIZATION", "AVAILABILITY", "ASSIGNED JOBS", "COMPLETED JOBS", "ACTIVE JOBS"])
    for mech in data["mechanics_performance"]:
        writer.writerow([
            mech.get("name", ""),
            mech.get("specialization", "General"),
            mech.get("availability_status", "Available"),
            mech.get("total_assigned_jobs", 0),
            mech.get("completed_jobs", 0),
            mech.get("active_jobs", 0)
        ])
    writer.writerow([])

    return output.getvalue()
