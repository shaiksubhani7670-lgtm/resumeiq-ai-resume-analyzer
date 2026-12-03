"""Authentication, password hashing, CSRF protection, and validation helpers."""

import re
import secrets
from functools import wraps
from typing import Callable

from flask import abort, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using PBKDF2-SHA256."""
    return generate_password_hash(plain_password, method="pbkdf2:sha256", salt_length=16)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return check_password_hash(password_hash, plain_password)


def validate_email(email: str) -> bool:
    """Return True if email matches standard format."""
    return bool(email and len(email) <= 254 and EMAIL_REGEX.match(email.strip()))


def get_or_create_csrf_token() -> str:
    """Return the active session CSRF token, creating one if absent."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def validate_csrf_request() -> None:
    """Verify CSRF token on state-changing requests (POST/PUT/PATCH/DELETE)."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    expected = session.get("csrf_token")
    provided = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
    if not provided and request.is_json:
        payload = request.get_json(silent=True) or {}
        provided = payload.get("csrf_token")
    if not expected or not provided or not secrets.compare_digest(str(expected), str(provided)):
        if request.path.startswith("/api/"):
            abort(403, description="Invalid or missing security token.")
        abort(403, description="Session security check failed. Please refresh and try again.")


def login_required(view: Callable) -> Callable:
    """Protect routes so only authenticated users can access them."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("signin", next=request.path))
        return view(*args, **kwargs)

    return wrapped
