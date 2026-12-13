from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import bcrypt
import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import select

from app.database import get_session
from app.limiter import limiter
from app.models import User
from db.unlock import unlock_user


@pytest.mark.integration
def test_register_user_with_valid_email_persists_hashed_password(
    db_app: Flask, client: FlaskClient
) -> None:
    email = f"valid-{uuid4()}@example.com"
    password = "correct-password"  # nosec B105 # dane testowe, nie sekret

    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )

    assert response.status_code == 201
    tokens = response.get_json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["token_type"] == "Bearer"

    with db_app.app_context():
        user = get_session().scalar(select(User).where(User.email == email))
        assert user is not None
        assert user.password_hash != password
        assert bcrypt.checkpw(password.encode(), user.password_hash.encode())


@pytest.mark.integration
def test_register_user_with_invalid_email_is_rejected_and_not_saved(
    db_app: Flask, client: FlaskClient
) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": "invalid-email", "password": "correct-password"},  # nosec B105 # dane testowe, nie sekret
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "invalid email"}

    with db_app.app_context():
        users = get_session().scalars(select(User)).all()
        assert users == []


@pytest.mark.integration
def test_login_refresh_and_logout_session_lifecycle(
    client: FlaskClient, register_user
) -> None:
    user = register_user()

    login_response = client.post(
        "/api/auth/login",
        json={"email": user["email"], "password": user["password"]},
    )
    assert login_response.status_code == 200
    login_tokens = login_response.get_json()

    refresh_response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": login_tokens["refresh_token"]},
    )
    assert refresh_response.status_code == 200
    refreshed_tokens = refresh_response.get_json()
    assert refreshed_tokens["refresh_token"] != login_tokens["refresh_token"]

    reused_response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": login_tokens["refresh_token"]},
    )
    assert reused_response.status_code == 401

    logout_response = client.post(
        "/api/auth/logout",
        json={"refresh_token": refreshed_tokens["refresh_token"]},
    )
    assert logout_response.status_code == 204

    after_logout_response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": refreshed_tokens["refresh_token"]},
    )
    assert after_logout_response.status_code == 401


def _login(client: FlaskClient, email: str, password: str, ip: str):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
        environ_base={"REMOTE_ADDR": ip},
    )


@pytest.mark.integration
def test_one_ip_is_limited_without_locking_out_the_owner(
    client: FlaskClient, register_user
) -> None:
    user = register_user()
    for _ in range(10):
        response = _login(client, user["email"], "wrong-password", "10.0.0.1")
        assert response.status_code == 401
    for _ in range(30):
        response = _login(client, user["email"], "wrong-password", "10.0.0.1")
        assert response.status_code == 429

    owner = _login(client, user["email"], user["password"], "10.0.0.2")
    assert owner.status_code == 200


@pytest.mark.integration
def test_one_ip_cannot_try_many_accounts(client: FlaskClient) -> None:
    for i in range(100):
        response = _login(client, f"u{i}@example.com", "wrong", "10.0.0.1")
        assert response.status_code == 401
    blocked = _login(client, "u100@example.com", "wrong", "10.0.0.1")
    assert blocked.status_code == 429
    assert blocked.get_json() == {"error": "Too many attempts. Try again later."}


@pytest.mark.integration
def test_parallel_attempts_cannot_pass_the_limit(db_app: Flask) -> None:
    def attempt(_) -> int:
        client = db_app.test_client()
        return _login(client, "a@example.com", "wrong", "10.0.0.1").status_code

    with ThreadPoolExecutor(50) as pool:
        codes = list(pool.map(attempt, range(50)))
    assert codes.count(401) == 10
    assert codes.count(429) == 40


@pytest.mark.integration
def test_account_locks_after_failures_from_many_ips_and_can_be_unlocked(
    db_app: Flask, client: FlaskClient, register_user
) -> None:
    user = register_user()

    def fail(times: int) -> None:
        for i in range(times):
            ip = f"10.0.{i}.1"
            response = _login(client, user["email"], "wrong-password", ip)
            assert response.status_code == 401

    def owner_status() -> int:
        return _login(
            client, user["email"], user["password"], "10.9.9.9"
        ).status_code

    def stored_user():
        return get_session().scalar(
            select(User).where(User.email == user["email"])
        )

    # a successful login resets the counter
    fail(19)
    assert owner_status() == 200

    limiter.reset()
    fail(20)
    assert owner_status() == 401

    with db_app.app_context():
        remaining = stored_user().locked_until - datetime.now(timezone.utc)
        assert timedelta(minutes=14) < remaining <= timedelta(minutes=15)
        stored_user().locked_until = datetime.now(timezone.utc)
        get_session().commit()
    assert owner_status() == 200

    limiter.reset()
    fail(20)
    with db_app.app_context():
        assert unlock_user(user["email"].upper())
        assert not unlock_user("nobody@example.com")
    assert owner_status() == 200


@pytest.mark.integration
def test_registration_is_limited_per_ip(client: FlaskClient) -> None:
    for i in range(10):
        response = client.post("/api/auth/register", json={"email": "bad"})
        assert response.status_code == 400
    response = client.post("/api/auth/register", json={"email": "bad"})
    assert response.status_code == 429


@pytest.mark.integration
@pytest.mark.parametrize(
    "body",
    [
        {"email": 123, "password": "correct-password"},  # nosec B105 # dane testowe, nie sekret
        {"email": "a@example.com", "password": 123},  # nosec B105 # dane testowe, nie sekret
        ["not", "an", "object"],
    ],
)
def test_login_rejects_wrong_types(client: FlaskClient, body) -> None:
    assert client.post("/api/auth/login", json=body).status_code == 400
