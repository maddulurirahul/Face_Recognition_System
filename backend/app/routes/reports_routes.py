from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Attendance, Person


router = APIRouter()


@router.get("/summary")
def get_report_summary(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date.",
        )

    total_students = (
        db.query(func.count(Person.id))
        .filter(
            Person.person_type == "student",
            Person.is_active.is_(True),
        )
        .scalar()
        or 0
    )

    record_query = (
        db.query(Attendance)
        .join(Person, Attendance.person_id == Person.id)
        .filter(Person.person_type == "student")
    )

    if start_date:
        record_query = record_query.filter(
            Attendance.attendance_date >= start_date
        )

    if end_date:
        record_query = record_query.filter(
            Attendance.attendance_date <= end_date
        )

    total_records = record_query.count()
    present_count = record_query.filter(
        Attendance.status == "Present"
    ).count()
    absent_count = record_query.filter(
        Attendance.status == "Absent"
    ).count()

    recorded_status_rate = (
        (present_count / (present_count + absent_count)) * 100
        if present_count + absent_count > 0
        else None
    )

    class_rows = (
        record_query
        .with_entities(
            func.coalesce(Person.class_name, "Unassigned").label("class_name"),
            func.count(Attendance.id).label("total"),
            func.sum(
                case(
                    (Attendance.status == "Present", 1),
                    else_=0,
                )
            ).label("present"),
            func.sum(
                case(
                    (Attendance.status == "Absent", 1),
                    else_=0,
                )
            ).label("absent"),
        )
        .group_by(func.coalesce(Person.class_name, "Unassigned"))
        .order_by(func.coalesce(Person.class_name, "Unassigned").asc())
        .all()
    )

    by_class = [
        {
            "class_name": row.class_name,
            "total": row.total,
            "present": row.present or 0,
            "absent": row.absent or 0,
        }
        for row in class_rows
    ]

    daily_rows = (
        record_query
        .with_entities(
            Attendance.attendance_date.label("date"),
            func.count(Attendance.id).label("total"),
            func.sum(
                case(
                    (Attendance.status == "Present", 1),
                    else_=0,
                )
            ).label("present"),
            func.sum(
                case(
                    (Attendance.status == "Absent", 1),
                    else_=0,
                )
            ).label("absent"),
        )
        .group_by(Attendance.attendance_date)
        .order_by(Attendance.attendance_date.asc())
        .all()
    )

    daily = [
        {
            "date": row.date.isoformat(),
            "total": row.total,
            "present": row.present or 0,
            "absent": row.absent or 0,
        }
        for row in daily_rows
    ]

    source_rows = (
        record_query
        .with_entities(
            Attendance.source.label("source"),
            func.count(Attendance.id).label("total"),
        )
        .group_by(Attendance.source)
        .all()
    )
    source_counts = {
        row.source: row.total
        for row in source_rows
    }
    by_source = {
        "manual": source_counts.get("manual", 0),
        "automatic": source_counts.get("automatic", 0),
    }

    return {
        "total_students": total_students,
        "total_records": total_records,
        "present_count": present_count,
        "absent_count": absent_count,
        "recorded_status_rate": recorded_status_rate,
        "by_class": by_class,
        "daily": daily,
        "by_source": by_source,
    }
