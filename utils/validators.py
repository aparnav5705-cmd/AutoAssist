"""
Input validation utilities for AutoAssist.
Validates email, password strength, phone numbers, and required fields.
"""

import re

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,20}$")

def validate_email_format(email: str):
    """Check if the email string matches valid email format."""
    if not email or not isinstance(email, str):
        return False, "Email address is required."
    clean_email = email.strip()
    if not EMAIL_REGEX.match(clean_email):
        return False, "Invalid email address format."
    return True, clean_email.lower()

def validate_password_strength(password: str):
    """
    Validate password strength:
    - Minimum 8 characters
    - Must contain at least one letter and at least one number
    """
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(c.isalpha() for c in password):
        return False, "Password must contain at least one letter."
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one number."
    return True, None

def validate_phone_format(phone: str):
    """Validate phone number string."""
    if not phone or not isinstance(phone, str):
        return False, "Phone number is required."
    clean_phone = phone.strip()
    if not PHONE_REGEX.match(clean_phone):
        return False, "Invalid phone number format. Please provide 7-20 digits."
    return True, clean_phone
