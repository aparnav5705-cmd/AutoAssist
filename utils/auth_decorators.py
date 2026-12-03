"""
Role-Based Access Control (RBAC) and authentication decorators for AutoAssist.
Protects routes according to session state and role permissions.
"""

from functools import wraps
from flask import session, redirect, url_for, flash, request, abort, render_template

def login_required(f):
    """Ensure user is logged in before accessing the view."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*allowed_roles):
    """
    Ensure user has one of the allowed roles ('customer', 'workshop_admin', 'mechanic').
    Returns HTTP 403 Forbidden for unauthorized logged-in users.
    """
    normalized_allowed = set(allowed_roles)

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for("auth.login", next=request.path))

            user_role = session.get("user_role")
            if user_role not in normalized_allowed:
                # Return proper 403 status code with unauthorized message
                return render_template(
                    "base.html",
                    unauthorized_error=True,
                    user_role=user_role,
                    allowed_roles=list(allowed_roles)
                ), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def customer_required(f):
    """Restricts route exclusively to customer users."""
    return role_required("customer")(f)

def workshop_required(f):
    """Restricts route to workshop administrators."""
    return role_required("workshop_admin")(f)

def admin_required(f):
    """Restricts route to system administrators or workshop administrators."""
    return role_required("admin", "workshop_admin")(f)

def mechanic_required(f):
    """Restricts route to mechanics."""
    return role_required("mechanic")(f)

