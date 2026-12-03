"""
Automated Test Suite for AutoAssist Phase 2: Authentication & Password Reset.
Covers registration, login, logout, RBAC, forgot password, token hashing, single-use tokens, and token expiration.
"""

import unittest
import sqlite3
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import create_app
from database import get_db, init_db, query_db, execute_db
from seed import seed_database
from services.auth_service import (
    register_user,
    authenticate_user,
    create_password_reset_token,
    verify_password_reset_token,
    reset_password_with_token
)

class TestAuth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db = Path(__file__).resolve().parent.parent / "instance" / "test_autoassist.db"
        if cls.test_db.exists():
            try:
                cls.test_db.unlink()
            except PermissionError:
                pass

        cls.app = create_app("testing")
        with cls.app.app_context():
            init_db(cls.app.config["DATABASE"])
            seed_database(cls.app.config["DATABASE"], force=True)

    @classmethod
    def tearDownClass(cls):
        if cls.test_db.exists():
            try:
                cls.test_db.unlink()
            except PermissionError:
                pass

    def setUp(self):
        self.client = self.app.test_client()

    # --- 1. REGISTRATION TESTS ---

    def test_customer_registration_success(self):
        """Verify successful registration of a customer."""
        with self.app.app_context():
            success, user_id, msg = register_user(
                name="Alice Test",
                email="alice.test@example.com",
                phone="+1888000111",
                password="SecurePassword123",
                confirm_password="SecurePassword123",
                role="customer"
            )
            self.assertTrue(success)
            self.assertIsNotNone(user_id)
            user = query_db("SELECT * FROM users WHERE email = ?", ("alice.test@example.com",), one=True)
            self.assertEqual(user["role"], "customer")
            self.assertEqual(user["status"], "active")
            # Verify plain-text password is NOT stored
            self.assertNotEqual(user["password_hash"], "SecurePassword123")

    def test_workshop_registration_success(self):
        """Verify successful registration of a workshop admin with workshop record."""
        with self.app.app_context():
            success, user_id, msg = register_user(
                name="Bob Workshop",
                email="bob.workshop@example.com",
                phone="+1888000222",
                password="SecurePassword123",
                confirm_password="SecurePassword123",
                role="workshop_admin",
                workshop_name="Bob's Tuning Hub",
                workshop_address="45 Industrial Ave",
                workshop_city="Portland",
                workshop_state="OR",
                workshop_postal="97201"
            )
            self.assertTrue(success)
            workshop = query_db("SELECT * FROM workshops WHERE owner_id = ?", (user_id,), one=True)
            self.assertIsNotNone(workshop)
            self.assertEqual(workshop["name"], "Bob's Tuning Hub")

    def test_registration_validation_errors(self):
        """Verify duplicate email, invalid email, weak password, and password mismatch."""
        with self.app.app_context():
            # Duplicate email (already seeded customer)
            ok, _, err = register_user(
                name="Duplicate", email="emily.watson@gmail.com", phone="+1999888777",
                password="Password123", confirm_password="Password123"
            )
            self.assertFalse(ok)
            self.assertIn("already exists", err)

            # Invalid email format
            ok, _, err = register_user(
                name="Bad Email", email="notanemail", phone="+1999888776",
                password="Password123", confirm_password="Password123"
            )
            self.assertFalse(ok)
            self.assertIn("Invalid email", err)

            # Password mismatch
            ok, _, err = register_user(
                name="Mismatch", email="mismatch@test.com", phone="+1999888775",
                password="Password123", confirm_password="Password999"
            )
            self.assertFalse(ok)
            self.assertIn("match", err)

            # Weak password (< 8 chars)
            ok, _, err = register_user(
                name="Weak", email="weak@test.com", phone="+1999888774",
                password="p1", confirm_password="p1"
            )
            self.assertFalse(ok)
            self.assertIn("at least 8 characters", err)

    # --- 2. AUTHENTICATION & LOGIN TESTS ---

    def test_login_success_and_session(self):
        """Verify login establishes session and sets role correctly."""
        # Emily Watson is a seeded customer
        res = self.client.post("/login", data={
            "email": "emily.watson@gmail.com",
            "password": "Customer@123"
        }, follow_redirects=False)

        # Should redirect to customer dashboard
        self.assertEqual(res.status_code, 302)
        self.assertIn("/customer/dashboard", res.headers["Location"])

        # Check session
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("user_email"), "emily.watson@gmail.com")
            self.assertEqual(sess.get("user_role"), "customer")

    def test_login_invalid_credentials(self):
        """Verify rejection of incorrect password and non-existent email."""
        with self.app.app_context():
            # Wrong password
            ok, user, msg = authenticate_user("emily.watson@gmail.com", "WrongPassword!")
            self.assertFalse(ok)
            self.assertIsNone(user)

            # Non-existent email
            ok, user, msg = authenticate_user("nobody@unknown.com", "SomePassword123")
            self.assertFalse(ok)
            self.assertIsNone(user)

    def test_logout(self):
        """Verify logout clears session and redirects to login."""
        # Login first
        self.client.post("/login", data={
            "email": "emily.watson@gmail.com",
            "password": "Customer@123"
        })
        # Logout
        res = self.client.get("/logout", follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    # --- 3. ROLE-BASED ACCESS CONTROL (RBAC) TESTS ---

    def test_unauthenticated_access_redirects(self):
        """Verify unauthenticated user cannot access protected dashboards."""
        res_cust = self.client.get("/customer/dashboard")
        self.assertEqual(res_cust.status_code, 302)
        self.assertIn("/login", res_cust.headers["Location"])

        res_ws = self.client.get("/workshop/dashboard")
        self.assertEqual(res_ws.status_code, 302)
        self.assertIn("/login", res_ws.headers["Location"])

        res_adm = self.client.get("/admin/dashboard")
        self.assertEqual(res_adm.status_code, 403)

    def test_role_restrictions_return_403(self):
        """Verify that customer accessing admin or workshop receives 403 Forbidden."""
        # Log in as Customer
        self.client.post("/login", data={
            "email": "emily.watson@gmail.com",
            "password": "Customer@123"
        })

        # Customer accessing Admin route -> 403 Forbidden
        res = self.client.get("/admin/dashboard")
        self.assertEqual(res.status_code, 403)

        # Customer accessing Workshop route -> 403 Forbidden
        res_ws = self.client.get("/workshop/dashboard")
        self.assertEqual(res_ws.status_code, 403)

    def test_admin_role_removed_returns_403(self):
        """Verify System Admin role is removed and legacy admin routes return 403 Forbidden."""
        res = self.client.get("/admin/dashboard")
        self.assertEqual(res.status_code, 403)

    def test_workshop_access_allowed(self):
        """Verify workshop admin can access workshop dashboard."""
        self.client.post("/login", data={
            "email": "marcus@apexgarage.com",
            "password": "Workshop@123"
        })
        res = self.client.get("/workshop/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Workshop", res.data)

    # --- 4. FORGOT PASSWORD & SECURE TOKEN RESET TESTS ---

    def test_forgot_password_and_token_hashing(self):
        """
        Verify:
        - Reset token is generated.
        - Raw token is NEVER stored in database.
        - Only token_hash is stored.
        """
        with self.app.app_context():
            ok, user, raw_token, msg = create_password_reset_token("emily.watson@gmail.com")
            self.assertTrue(ok)
            self.assertIsNotNone(raw_token)

            # Query database directly to inspect stored fields
            token_rows = query_db(
                "SELECT * FROM password_reset_tokens WHERE user_id = ? ORDER BY id DESC",
                (user["id"],)
            )
            latest = token_rows[0]

            # Raw token must NOT equal stored value
            self.assertNotEqual(latest["token_hash"], raw_token)

            # Stored value must equal SHA-256 hash of raw_token
            expected_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
            self.assertEqual(latest["token_hash"], expected_hash)
            self.assertEqual(latest["used"], 0)

    def test_password_reset_flow_and_single_use(self):
        """
        Verify full reset flow:
        - Verify token
        - Reset password
        - Check token becomes used (single use)
        - Token cannot be reused
        - Login with new password succeeds, old password fails
        """
        with self.app.app_context():
            # 1. Register a dedicated test user so shared seed fixtures are preserved
            register_user(
                name="Reset Tester",
                email="reset.tester@example.com",
                phone="+1777000999",
                password="OldOriginalPassword123",
                confirm_password="OldOriginalPassword123",
                role="customer"
            )

            # 2. Create token for reset tester
            _, user, raw_token, _ = create_password_reset_token("reset.tester@example.com")

            # 3. Reset password
            new_pw = "NewBrandPassword2026!"
            reset_ok, reset_msg = reset_password_with_token(raw_token, new_pw, new_pw)
            self.assertTrue(reset_ok)

            # 4. Verify token is now marked as used
            is_valid, _, _, err_msg = verify_password_reset_token(raw_token)
            self.assertFalse(is_valid)
            self.assertIn("already been used", err_msg)

            # 5. Attempting to reset again with same token must fail
            retry_ok, retry_msg = reset_password_with_token(raw_token, "AnotherPassword123", "AnotherPassword123")
            self.assertFalse(retry_ok)
            self.assertIn("already been used", retry_msg)

            # 6. Old password must fail
            auth_old_ok, _, _ = authenticate_user("reset.tester@example.com", "OldOriginalPassword123")
            self.assertFalse(auth_old_ok)

            # 7. New password must succeed
            auth_new_ok, auth_user, _ = authenticate_user("reset.tester@example.com", new_pw)
            self.assertTrue(auth_new_ok)
            self.assertIsNotNone(auth_user)

    def test_expired_token_rejected(self):
        """Verify that an expired reset token is rejected."""
        with self.app.app_context():
            # Insert artificially expired token
            expired_time = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")
            raw_token = "fake-expired-raw-token-12345"
            token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

            execute_db(
                "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, used) VALUES (1, ?, ?, 0)",
                (token_hash, expired_time)
            )

            is_valid, _, _, err_msg = verify_password_reset_token(raw_token)
            self.assertFalse(is_valid)
            self.assertIn("expired", err_msg.lower())

if __name__ == "__main__":
    unittest.main()
