import unittest
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Attendance, Admin, Person
from app.routes.attendance_routes import (
    AttendanceCreate,
    AttendanceUpdate,
    attendance_response,
    mark_attendance,
    update_attendance,
)
from app.security import get_current_admin
from app.services.attendance_service import (
    DuplicateAttendanceError,
    create_attendance,
)


class AttendanceWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()

        self.student = Person(
            person_code="ATTENDANCE-SYNTHETIC-001",
            full_name="Synthetic Attendance Student",
            person_type="student",
            is_active=True,
        )
        self.inactive_student = Person(
            person_code="ATTENDANCE-SYNTHETIC-002",
            full_name="Inactive Synthetic Student",
            person_type="student",
            is_active=False,
        )
        self.employee = Person(
            person_code="ATTENDANCE-SYNTHETIC-EMPLOYEE",
            full_name="Synthetic Employee",
            person_type="employee",
            is_active=True,
        )
        self.admin = Admin(
            username="synthetic-admin",
            email="synthetic-admin@example.invalid",
            hashed_password="not-a-real-password-hash",
            is_active=True,
        )
        self.session.add_all(
            [
                self.student,
                self.inactive_student,
                self.employee,
                self.admin,
            ]
        )
        self.session.commit()
        self.session.refresh(self.student)
        self.session.refresh(self.inactive_student)
        self.session.refresh(self.admin)

    def tearDown(self):
        self.session.rollback()
        self.session.close()
        self.engine.dispose()

    def test_manual_attendance_creation_uses_utc_and_date(self):
        response = mark_attendance(
            AttendanceCreate(
                person_code=self.student.person_code,
                attendance_date=date(2026, 3, 14),
            ),
            self.session,
            self.admin,
        )

        self.assertEqual(response["attendance_date"], date(2026, 3, 14))
        self.assertEqual(response["check_in_time"].utcoffset(), timedelta(0))
        self.assertEqual(response["source"], "manual")

    def test_manual_attendance_can_record_absent_status(self):
        response = mark_attendance(
            AttendanceCreate(
                person_code=self.student.person_code,
                attendance_date=date(2026, 3, 14),
                status="Absent",
            ),
            self.session,
            self.admin,
        )

        self.assertEqual(response["status"], "Absent")

    def test_utc_timestamp_determines_default_attendance_date(self):
        local_timestamp = datetime(
            2026,
            3,
            14,
            1,
            0,
            tzinfo=timezone(timedelta(hours=5, minutes=30)),
        )
        record = create_attendance(
            self.session,
            self.student.id,
            source="manual",
            timestamp=local_timestamp,
        )

        self.assertEqual(record.attendance_date, date(2026, 3, 13))
        self.assertEqual(
            attendance_response(record)["check_in_time"].utcoffset(),
            timedelta(0),
        )

    def test_duplicate_attendance_is_rejected(self):
        payload = AttendanceCreate(
            person_code=self.student.person_code,
            attendance_date=date(2026, 3, 14),
        )
        mark_attendance(payload, self.session, self.admin)
        with self.assertRaises(HTTPException) as duplicate:
            mark_attendance(payload, self.session, self.admin)

        self.assertEqual(duplicate.exception.status_code, 409)
        self.assertEqual(self.session.query(Attendance).count(), 1)

    def test_database_unique_constraint_blocks_duplicate(self):
        record = create_attendance(
            self.session,
            self.student.id,
            attendance_date=date(2026, 3, 14),
            source="manual",
        )
        duplicate = Attendance(
            person_id=self.student.id,
            attendance_date=record.attendance_date,
            check_in_time=datetime.now(timezone.utc),
            status="Present",
            source="manual",
        )
        self.session.add(duplicate)

        with self.assertRaises(IntegrityError):
            self.session.commit()
        self.session.rollback()

    def test_inactive_and_nonexistent_students_are_rejected(self):
        with self.assertRaises(HTTPException) as inactive:
            mark_attendance(
                AttendanceCreate(
                    person_code=self.inactive_student.person_code
                ),
                self.session,
                self.admin,
            )
        with self.assertRaises(HTTPException) as nonexistent:
            mark_attendance(
                AttendanceCreate(person_code="UNKNOWN-SYNTHETIC"),
                self.session,
                self.admin,
            )

        self.assertEqual(inactive.exception.status_code, 400)
        self.assertEqual(nonexistent.exception.status_code, 404)

    def test_employee_cannot_receive_student_attendance(self):
        with self.assertRaises(HTTPException) as raised:
            mark_attendance(
                AttendanceCreate(person_code=self.employee.person_code),
                self.session,
                self.admin,
            )

        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(self.session.query(Attendance).count(), 0)

    def test_student_attendance_status_can_be_corrected_by_admin(self):
        created = mark_attendance(
            AttendanceCreate(person_code=self.student.person_code),
            self.session,
            self.admin,
        )
        updated = update_attendance(
            created["id"],
            AttendanceUpdate(status="Absent"),
            self.session,
            self.admin,
        )

        self.assertEqual(updated["status"], "Absent")
        self.assertEqual(
            self.session.query(Attendance).one().admin_id,
            self.admin.id,
        )

    def test_unauthorized_attendance_request_is_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            get_current_admin(token="invalid-token", db=self.session)
        self.assertEqual(raised.exception.status_code, 401)

    def test_attendance_routes_remain_protected(self):
        import main

        operations = main.app.openapi()["paths"]["/api/attendance/"]
        self.assertTrue(operations["get"].get("security"))
        self.assertTrue(operations["post"].get("security"))
        self.assertTrue(
            main.app.openapi()["paths"]["/api/attendance/{attendance_id}"][
                "patch"
            ].get("security")
        )


if __name__ == "__main__":
    unittest.main()
