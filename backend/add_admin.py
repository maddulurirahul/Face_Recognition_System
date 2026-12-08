from getpass import getpass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Admin
from app.security import hash_password


def add_admin(db: Session, username: str, email: str, password: str) -> Admin:
    username = username.strip()
    email = email.strip().lower()

    if not username or len(username) > 50:
        raise ValueError("Username must contain between 1 and 50 characters.")
    if not email or len(email) > 255 or "@" not in email:
        raise ValueError("A valid email address is required.")
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")

    if db.query(Admin).filter(Admin.username == username).first():
        raise ValueError("An administrator with that username already exists.")
    if db.query(Admin).filter(Admin.email == email).first():
        raise ValueError("An administrator with that email already exists.")

    admin = Admin(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        is_active=True,
    )
    db.add(admin)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "An administrator with that username or email already exists."
        ) from exc

    db.refresh(admin)
    return admin


def main() -> int:
    print("Add a FaceLog AI administrator.")
    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass("Password (minimum 12 characters): ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("Passwords do not match.")
        return 1

    db = SessionLocal()
    try:
        add_admin(db, username, email, password)
    except ValueError as exc:
        print(str(exc))
        return 1
    finally:
        db.close()

    print("Administrator account created successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
