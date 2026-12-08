from sqlalchemy.orm import Session

from app.models import Person, FaceEmbedding

def get_authorized_student(
    db: Session,
    student_id: int,
) -> Person:
    """
    Return an active student only when biometric consent
    is currently granted.
    """

    student = (
        db.query(Person)
        .filter(
            Person.id == student_id,
            Person.person_type == "student",
            Person.is_active.is_(True),
            Person.biometric_consent.is_(True),
            Person.consent_recorded_at.isnot(None),
        )
        .first()
    )

    if student is None:
        raise PermissionError(
            "Student is inactive, not found, or lacks recorded biometric consent."
        )

    return student

def get_active_embeddings(
    db: Session,
    student_id: int,
) -> list[FaceEmbedding]:
    """
    Retrieve active embeddings only after rechecking consent.
    """

    student = get_authorized_student(db, student_id)

    return (
        db.query(FaceEmbedding)
        .filter(
            FaceEmbedding.person_id == student.id,
            FaceEmbedding.is_active.is_(True),
        )
        .all()
    )
