import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_limiter.util import get_remote_address
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.auth.service import (
    create_access_token,
    create_refresh_token,
    hash_password,
    revoke_refresh_token,
    rotate_refresh_token,
    verify_password,
)
from app.database import get_session
from app.limiter import limiter
from app.models import User, UserRole


auth_bp = Blueprint("auth", __name__)
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 12
# Higher than the per IP and email limit, so one address cannot lock an account
# quickly; it stops guessing spread over many addresses.
MAX_LOGIN_ATTEMPTS = 20
LOCKOUT_DURATION = timedelta(minutes=15)
# One message for every failure, so it does not reveal which accounts exist.
LOGIN_FAILED = "Invalid credentials or too many attempts. Try again later."
# Checked when there is no usable account, so response time does not reveal it.
DUMMY_HASH = hash_password("dummy-password")


def _ip_and_email() -> str:
    data = request.get_json(silent=True)
    email = data.get("email") if isinstance(data, dict) else None
    return f"{get_remote_address()}:{str(email).strip().lower()}"


@auth_bp.post("/register")
@limiter.limit("10 per hour")
def register():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify(error="request body must be an object"), 400
    email = data.get("email")
    password = data.get("password", "")
    first_name = data.get("first_name")
    last_name = data.get("last_name")
    first_name = first_name.strip() if isinstance(first_name, str) else None
    last_name = last_name.strip() if isinstance(last_name, str) else None
    if not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email.strip()):
        return jsonify(error="invalid email"), 400
    email = email.strip().lower()
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        return jsonify(
            error=f"password must be at least {MIN_PASSWORD_LENGTH} characters"
        ), 400
    if (first_name and len(first_name) > 100) or (
        last_name and len(last_name) > 100
    ):
        return jsonify(error="first name or last name too long"), 400

    user = User(
        email=email,
        password_hash=hash_password(password),
        first_name=first_name,
        last_name=last_name,
        role=UserRole.CLIENT,
    )
    session = get_session()
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return jsonify(error="Email already registered"), 409

    return _tokens(user), 201


@auth_bp.post("/login")
# Every attempt counts, before the password check. Counting only failures
# (deduct_when) lets parallel requests pass the limit.
@limiter.limit("100 per 15 minutes")
@limiter.limit("10 per 15 minutes", key_func=_ip_and_email)
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="request body must be an object"), 400
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify(error="email and password are required"), 400

    session = get_session()
    # The row lock stops parallel requests from slipping past the counter.
    user = session.scalar(
        select(User)
        .where(User.email == email.strip().lower())
        .with_for_update()
    )
    now = datetime.now(timezone.utc)
    if user is None or (user.locked_until and user.locked_until > now):
        verify_password(password, DUMMY_HASH)
        return jsonify(error=LOGIN_FAILED), 401
    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_LOGIN_ATTEMPTS:
            user.failed_login_attempts = 0
            user.locked_until = now + LOCKOUT_DURATION
        session.commit()
        return jsonify(error=LOGIN_FAILED), 401

    user.failed_login_attempts = 0
    user.locked_until = None
    session.commit()
    return _tokens(user)


@auth_bp.post("/refresh")
def refresh():
    token = (request.get_json(silent=True) or {}).get("refresh_token", "")
    try:
        row, new_refresh_token = rotate_refresh_token(token)
    except ValueError:
        return jsonify(error="Invalid refresh token"), 401
    return jsonify(
        access_token=create_access_token(row.id, row.role.value),
        refresh_token=new_refresh_token,
        token_type="Bearer",  # nosec B106 # typ tokena OAuth2, nie haslo
    )


@auth_bp.post("/logout")
def logout():
    token = (request.get_json(silent=True) or {}).get("refresh_token", "")
    revoke_refresh_token(token)
    return "", 204


def _tokens(user: User) -> tuple:
    return jsonify(
        access_token=create_access_token(user.id, user.role.value),
        refresh_token=create_refresh_token(user.id),
        token_type="Bearer",  # nosec B106 # typ tokena OAuth2, nie haslo
    )
