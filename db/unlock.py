"""Unlock an account: python -m db.unlock user@example.com"""

import sys

from sqlalchemy import select

from app import create_app
from app.database import get_session
from app.models import User


def unlock_user(email: str) -> bool:
    session = get_session()
    user = session.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        return False
    user.failed_login_attempts = 0
    user.locked_until = None
    session.commit()
    return True


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m db.unlock <email>")
    with create_app().app_context():
        if not unlock_user(sys.argv[1]):
            raise SystemExit("User not found")
    print("Account unlocked.")


if __name__ == "__main__":
    main()
