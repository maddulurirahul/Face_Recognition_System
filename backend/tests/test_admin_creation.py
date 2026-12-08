import unittest
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.requests import Request

from add_admin import add_admin
from app.database import Base
from app.models import Admin
from app.routes.auth_routes import login
from app.security import verify_password


def make_request():
    return Request(
        {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/auth/login",
            "raw_path": b"/api/auth/login",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }
    )


class AdminCreationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine)
        self.db = self.session_factory()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_creates_argon2_admin_that_can_log_in(self):
        password = "synthetic-strong-password"
        admin = add_admin(
            self.db,
            "new-admin",
            "new-admin@example.invalid",
            password,
        )

        self.assertNotEqual(admin.hashed_password, password)
        self.assertTrue(admin.hashed_password.startswith("$argon2"))
        self.assertTrue(verify_password(password, admin.hashed_password))

        with (
            patch("app.routes.auth_routes.ensure_login_allowed"),
            patch("app.routes.auth_routes.clear_failed_logins"),
        ):
            response = login(
                make_request(),
                SimpleNamespace(username="new-admin", password=password),
                db=self.db,
            )

        self.assertEqual(response["token_type"], "bearer")
        self.assertTrue(response["access_token"])

    def test_duplicate_username_does_not_change_existing_admin(self):
        original = add_admin(
            self.db,
            "existing-admin",
            "existing@example.invalid",
            "synthetic-original-password",
        )

        with self.assertRaisesRegex(ValueError, "username already exists"):
            add_admin(
                self.db,
                "existing-admin",
                "another@example.invalid",
                "synthetic-another-password",
            )

        self.assertEqual(self.db.query(Admin).count(), 1)
        self.assertEqual(
            self.db.query(Admin).filter_by(id=original.id).one().hashed_password,
            original.hashed_password,
        )

    def test_duplicate_email_is_rejected(self):
        add_admin(
            self.db,
            "first-admin",
            "shared@example.invalid",
            "synthetic-first-password",
        )

        with self.assertRaisesRegex(ValueError, "email already exists"):
            add_admin(
                self.db,
                "second-admin",
                "shared@example.invalid",
                "synthetic-second-password",
            )

        self.assertEqual(self.db.query(Admin).count(), 1)

    def test_short_password_is_rejected_without_creating_account(self):
        with self.assertRaisesRegex(ValueError, "at least 12 characters"):
            add_admin(
                self.db,
                "new-admin",
                "new-admin@example.invalid",
                "too-short",
            )

        self.assertEqual(self.db.query(Admin).count(), 0)


if __name__ == "__main__":
    unittest.main()
