from getpass import getpass

from app.database import Base, SessionLocal, engine
from app.models import Admin
from app.security import hash_password

def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if db.query(Admin).count() > 0:
            print("An administrator already exists. Setup stopped.")
            return

        print("Create the first FaceLog AI administrator.")
        username = input("Username: ").strip()
        email = input("Email: ").strip().lower()

        if not username or not email or "@" not in email:
            print("A valid username and email are required.")
            return

        password = getpass("Password (minimum 12 characters): ")
        confirmation = getpass("Confirm password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirmation:
            print("Passwords do not match.")
            return

        admin = Admin(
            username=username,
            email=email,
            hashed_password=hash_password(password),
            is_active=True,
        )

        db.add(admin)
        db.commit()
        print("Administrator account created successfully.")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
