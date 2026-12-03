"""
Authentication Controller for AutoAssist.
Handles registration (customer & workshop owner), login, logout,
separate admin login, forgot-password, and token-based password reset.
"""

from urllib.parse import urlparse, urljoin
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app

from services.auth_service import (
    register_user,
    authenticate_user,
    create_password_reset_token,
    verify_password_reset_token,
    reset_password_with_token
)
from services.email_service import send_password_reset_notification

auth_bp = Blueprint("auth", __name__)

def is_safe_redirect_url(target):
    """Ensure redirection targets are safe internal relative paths."""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ("http", "https") and ref_url.netloc == test_url.netloc

def get_role_dashboard_url(role):
    """Determine landing dashboard according to user role."""
    if role == "customer":
        return url_for("customer.dashboard")
    elif role == "workshop_admin":
        return url_for("workshop.dashboard")
    elif role == "mechanic":
        return url_for("mechanic.dashboard")
    elif role == "admin":
        return url_for("admin.dashboard")
    return url_for("main.index")

@auth_bp.route("/register", methods=["GET", "POST"])
@auth_bp.route("/auth/register", methods=["GET", "POST"])
def register():
    """Handle new user registration (Customer or Workshop Owner)."""
    if "user_id" in session:
        return redirect(get_role_dashboard_url(session.get("user_role")))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "customer").strip()

        workshop_name = request.form.get("workshop_name", "").strip()
        workshop_address = request.form.get("workshop_address", "").strip()
        workshop_city = request.form.get("workshop_city", "").strip()
        workshop_state = request.form.get("workshop_state", "").strip()
        workshop_postal = request.form.get("workshop_postal", "").strip()

        success, user_id, message = register_user(
            name=name,
            email=email,
            phone=phone,
            password=password,
            confirm_password=confirm_password,
            role=role,
            workshop_name=workshop_name,
            workshop_address=workshop_address,
            workshop_city=workshop_city,
            workshop_state=workshop_state,
            workshop_postal=workshop_postal
        )

        if success:
            flash(message, "success")
            return redirect(url_for("auth.login"))
        else:
            flash(message, "danger")
            return render_template(
                "auth/register.html",
                form_data={
                    "name": name,
                    "email": email,
                    "phone": phone,
                    "role": role,
                    "workshop_name": workshop_name,
                    "workshop_address": workshop_address,
                    "workshop_city": workshop_city,
                    "workshop_state": workshop_state,
                    "workshop_postal": workshop_postal
                }
            )

    return render_template("auth/register.html", form_data={})

@auth_bp.route("/login", methods=["GET", "POST"])
@auth_bp.route("/auth/login", methods=["GET", "POST"])
def login():
    """Handle user authentication for Customers, Workshops, and Mechanics."""
    if "user_id" in session and request.method == "GET":
        return redirect(get_role_dashboard_url(session.get("user_role")))

    next_url = request.args.get("next") or request.form.get("next")

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        success, user, message = authenticate_user(email, password)
        if success:
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]
            session["user_role"] = user["role"]

            flash(f"Welcome back, {user['name']}!", "success")

            if next_url and is_safe_redirect_url(next_url):
                return redirect(next_url)
            return redirect(get_role_dashboard_url(user["role"]))
        else:
            flash(message, "danger")
            return render_template("auth/login.html", email=email, next_url=next_url)

    return render_template("auth/login.html", next_url=next_url)



@auth_bp.route("/logout", methods=["GET", "POST"])
@auth_bp.route("/auth/logout", methods=["GET", "POST"])
def logout():
    """Terminates user session and redirects to login."""
    session.clear()
    flash("You have been successfully logged out.", "info")
    return redirect(url_for("auth.login"))

@auth_bp.route("/forgot-password", methods=["GET", "POST"])
@auth_bp.route("/auth/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Handle forgot password requests and generate secure token."""
    dev_reset_info = None

    if request.method == "POST":
        email = request.form.get("email", "").strip()

        success, user, raw_token, message = create_password_reset_token(email)
        if success:
            reset_url = url_for("auth.reset_password", token=raw_token, _external=True)
            result = send_password_reset_notification(user["email"], user["name"], reset_url)

            if result["sent"]:
                flash(result["message"], "success")
                return redirect(url_for("auth.login"))
            else:
                dev_reset_info = {
                    "method": result["method"],
                    "notice": result["message"],
                    "reset_url": reset_url,
                    "email": email
                }
        else:
            flash(message, "danger")

    return render_template("auth/forgot_password.html", dev_reset_info=dev_reset_info)

@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
@auth_bp.route("/auth/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    """Verify reset token and update user password."""
    is_valid, token_rec, user_rec, err_msg = verify_password_reset_token(token)
    if not is_valid:
        flash(err_msg, "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        success, message = reset_password_with_token(token, new_password, confirm_password)
        if success:
            flash(message, "success")
            return redirect(url_for("auth.login"))
        else:
            flash(message, "danger")
            return render_template("auth/reset_password.html", token=token, user_email=user_rec["email"])

    return render_template("auth/reset_password.html", token=token, user_email=user_rec["email"])
