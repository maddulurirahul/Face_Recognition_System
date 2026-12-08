from datetime import date, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Attendance, Person, Admin
from app.security import get_current_admin
from app.services.attendance_service import (
    AttendanceRecordNotFoundError,
    AttendanceStudentInactiveError,
    AttendanceStudentNotFoundError,
    DuplicateAttendanceError,
    create_attendance,
    update_attendance_status,
)


router = APIRouter()


# ==========================================
# 1. REQUEST SCHEMA
# ==========================================

class AttendanceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    person_code: str = Field(min_length=1, max_length=50)
    attendance_date: date | None = None
    status: Literal["Present", "Absent"] = "Present"

    @field_validator("person_code")
    @classmethod
    def clean_person_code(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Student ID cannot be empty.")
        return value


class AttendanceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["Present", "Absent"]

# ==========================================
# 2. RESPONSE FORMAT
# ==========================================

def attendance_response(record):
    check_in_time = record.check_in_time
    if check_in_time is not None:
        if check_in_time.tzinfo is None:
            check_in_time = check_in_time.replace(tzinfo=timezone.utc)
        else:
            check_in_time = check_in_time.astimezone(timezone.utc)

    return {
        "id": record.id,
        "person_code": record.person.person_code,
        "full_name": record.person.full_name,
        "class_name": record.person.class_name,
        "attendance_date": record.attendance_date,
        "check_in_time": check_in_time,
        "status": record.status,
        "source": record.source,
    }


# ==========================================
# 3. GET STUDENT ATTENDANCE RECORDS
# ==========================================

@router.get("/")
def get_attendance(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    student_code: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date.",
        )

    query = (
        db.query(Attendance)
        .join(Person)
        .filter(Person.person_type == "student")
    )

    if start_date:
        query = query.filter(
            Attendance.attendance_date >= start_date
        )

    if end_date:
        query = query.filter(
            Attendance.attendance_date <= end_date
        )

    if student_code:
        query = query.filter(
            Person.person_code == student_code.strip()
        )

    records = (
        query
        .order_by(
            Attendance.attendance_date.desc(),
            Attendance.id.desc(),
        )
        .all()
    )

    return [attendance_response(record) for record in records]


# ==========================================
# 4. MARK MANUAL STUDENT ATTENDANCE
# ==========================================

@router.post("/", status_code=status.HTTP_201_CREATED)
def mark_attendance(
    attendance_data: AttendanceCreate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    student_code = attendance_data.person_code.strip()

    student = (
        db.query(Person)
        .filter(
            Person.person_code == student_code,
            Person.person_type == "student",
        )
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found.",
        )

    if not student.is_active:
        raise HTTPException(
            status_code=400,
            detail="This student account is inactive.",
        )

    try:
        new_record = create_attendance(
            db,
            student.id,
            attendance_date=attendance_data.attendance_date,
            source="manual",
            status=attendance_data.status,
            admin_id=admin.id,
        )
    except DuplicateAttendanceError:
        raise HTTPException(
            status_code=409,
            detail="Attendance has already been recorded.",
        )
    except AttendanceStudentNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Student not found.",
        )
    except AttendanceStudentInactiveError:
        raise HTTPException(
            status_code=400,
            detail="This student account is inactive.",
        )

    return attendance_response(new_record)


@router.patch("/{attendance_id}")
def update_attendance(
    attendance_id: int,
    attendance_data: AttendanceUpdate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    try:
        record = update_attendance_status(
            db,
            attendance_id,
            attendance_data.status,
            admin.id,
        )
    except AttendanceRecordNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Attendance record not found.",
        )

    return attendance_response(record)
