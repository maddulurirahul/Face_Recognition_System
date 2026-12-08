import unittest
from datetime import date

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.database import Base, _enable_sqlite_foreign_keys
from app.models import Attendance


class DatabaseIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        event.listen(self.engine, "connect", _enable_sqlite_foreign_keys)
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()

    def tearDown(self):
        self.session.rollback()
        self.session.close()
        self.engine.dispose()

    def test_attendance_rejects_missing_student_foreign_key(self):
        self.session.add(
            Attendance(
                person_id=999,
                attendance_date=date(2026, 3, 14),
                status="Present",
                source="manual",
            )
        )

        with self.assertRaises(IntegrityError):
            self.session.commit()


if __name__ == "__main__":
    unittest.main()
