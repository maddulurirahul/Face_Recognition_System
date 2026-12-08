from datetime import date, datetime, timezone
from typing import Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Attendance, Person, utc_now


class AttendanceStudentNotFoundError(Exception):
    pass


class AttendanceStudentInactiveError(Exception):
    pass


class AttendanceConsentUnavailableError(Exception):
    pass


class DuplicateAttendanceError(Exception):
    pass


class AttendanceRecordNotFoundError(Exception):
    pass


def create_attendance(
    db: Session,
    student_id: int,
    *,
    attendance_date: date | None = None,
    source: Literal["manual", "automatic"],
    status: Literal["Present", "Absent"] = "Present",
    admin_id: int | None = None,
    require_biometric_consent: bool = False,
    timestamp: datetime | None = None,
) -> Attendance:
    student = (
        db.query(Person)
        .filter(
            Person.id == student_id,
            Person.person_type == "student",
        )
        .first()
    )
    if student is None:
        raise AttendanceStudentNotFoundError
    if not student.is_active:
        raise AttendanceStudentInactiveError
    if require_biometric_consent and not (
        student.biometric_consent and student.consent_recorded_at is not None
    ):
        raise AttendanceConsentUnavailableError

    check_in_time = timestamp or utc_now()
    if check_in_time.tzinfo is None or check_in_time.utcoffset() is None:
        raise ValueError("Attendance timestamp must be timezone-aware.")
    check_in_time = check_in_time.astimezone(timezone.utc)
    recorded_date = attendance_date or check_in_time.date()

    existing = (
        db.query(Attendance)
        .filter(
            Attendance.person_id == student.id,
            Attendance.attendance_date == recorded_date,
        )
        .first()
    )
    if existing is not None:
        raise DuplicateAttendanceError

    record = Attendance(
        person_id=student.id,
        attendance_date=recorded_date,
        check_in_time=check_in_time,
        status=status,
        source=source,
        admin_id=admin_id,
    )
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except IntegrityError as exc:
        db.rollback()
        concurrent_duplicate = (
            db.query(Attendance)
            .filter(
                Attendance.person_id == student.id,
                Attendance.attendance_date == recorded_date,
            )
            .first()
        )
        if concurrent_duplicate is not None:
            raise DuplicateAttendanceError from exc
        raise
    except Exception:
        db.rollback()
        raise

    return record


def update_attendance_status(
    db: Session,
    attendance_id: int,
    status: Literal["Present", "Absent"],
    admin_id: int,
) -> Attendance:
    record = (
        db.query(Attendance)
        .filter(Attendance.id == attendance_id)
        .first()
    )
    if record is None:
        raise AttendanceRecordNotFoundError

    record.status = status
    record.admin_id = admin_id
    try:
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        raise
    return record
