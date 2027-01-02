"""
Set new passwords for every admin and lecturer account.

Asks for each password in the terminal without showing it, and saves only the
bcrypt hash. Student accounts are not touched. Run from backend/:

    python scripts/set_staff_passwords.py
"""
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import models
from app.core import security
from app.core.database import SessionLocal

MIN_LENGTH = 12
MAX_BYTES = 72  # bcrypt cannot use more than this


def find_problem(password, current_hash):
    """Return why a password can't be used, or None if it is fine."""
    if len(password) < MIN_LENGTH:
        return f"Use at least {MIN_LENGTH} characters."
    if len(password.encode("utf-8")) > MAX_BYTES:
        return f"Too long: use at most {MAX_BYTES} characters."
    if security.verify_password(password, current_hash):
        return "That is the current password. Choose a new one."
    return None


def ask_password(user):
    """Ask until a valid password is typed twice. Return None to skip."""
    while True:
        password = getpass.getpass("  New password (Enter to skip): ")
        if not password:
            return None
        problem = find_problem(password, user.hashed_password)
        if problem:
            print(f"  {problem}")
            continue
        if getpass.getpass("  Type it again: ") != password:
            print("  The two passwords don't match. Try again.")
            continue
        return password


def main():
    if not sys.stdin.isatty():
        sys.exit("Run this in a terminal, so the passwords stay hidden.")

    db = SessionLocal()
    changed, skipped = [], []
    try:
        staff = (
            db.query(models.User)
            .filter(models.User.role != models.UserRole.STUDENT)
            .order_by(models.User.role, models.User.email)
            .all()
        )
        print(f"{len(staff)} admin and lecturer accounts. Nothing shows while you type.")
        for number, user in enumerate(staff, start=1):
            print(f"\n[{number}/{len(staff)}] {user.email} ({user.role.value})")
            password = ask_password(user)
            if password is None:
                skipped.append(user.email)
                print("  Skipped.")
                continue
            user.hashed_password = security.get_password_hash(password)
            email = user.email
            db.commit()
            changed.append(email)
            print("  Saved.")
    except (KeyboardInterrupt, EOFError):
        db.rollback()
        print("\n\nStopped. Accounts marked Saved are already changed.")
    finally:
        db.close()

    print(f"\nChanged: {', '.join(changed) or 'none'}")
    if skipped:
        print(f"Skipped, still using the old password: {', '.join(skipped)}")


if __name__ == "__main__":
    main()
