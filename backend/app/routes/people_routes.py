from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Person, BiometricConsent
from app.security import get_current_admin


router = APIRouter()


# ==========================================
# 1. STUDENT REQUEST SCHEMA
# ==========================================
class PersonCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    person_code: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=1, max_length=150)

    department: str | None = Field(default=None, max_length=100)
    class_name: str | None = Field(default=None, max_length=100)

    @field_validator("person_code", "full_name")
    @classmethod
    def remove_extra_spaces(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty.")

        return value

    @field_validator("department", "class_name")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()
        return value or None


# ==========================================
# 2. STUDENT RESPONSE SCHEMA
# ==========================================
class PersonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    person_code: str
    full_name: str
    person_type: str

    department: str | None
    class_name: str | None

    is_active: bool
    biometric_consent: bool

    created_at: datetime | None


# ==========================================
# 3. REGISTER STUDENT
# ==========================================
@router.post(
    "/",
    response_model=PersonResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_student(
    person_data: PersonCreate,
    db: Session = Depends(get_db),
):
    existing_person = (
        db.query(Person)
        .filter(Person.person_code == person_data.person_code)
        .first()
    )

    if existing_person:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This student ID is already registered.",
        )

    new_student = Person(
        person_code=person_data.person_code,
        full_name=person_data.full_name,
        person_type="student",
        department=person_data.department,
        class_name=person_data.class_name,
        is_active=True,
        biometric_consent=False,
    )

    try:
        db.add(new_student)
        db.commit()
        db.refresh(new_student)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This student ID is already registered.",
        )

    return new_student



# ==========================================
# 4. RECORD BIOMETRIC CONSENT
# ==========================================
class ConsentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["grant", "withdraw"]
    authorization_confirmed: bool = False
    authorization_reference: str | None = Field(default=None, min_length=1, max_length=100)
    consent_version: str | None = Field(default=None, min_length=1, max_length=30)

@router.post("/{student_id}/consent")
def record_biometric_consent(
    student_id: int,
    data: ConsentRequest,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
):
    student = (
        db.query(Person)
        .filter(
            Person.id == student_id,
            Person.person_type == "student",
        )
        .first()
    )

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    if data.action == "grant":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Consent grants are unavailable until an independent "
                "authorization verifier is configured."
            ),
        )

    student.biometric_consent = False
    student.consent_recorded_at = None

    # Immediately disable existing templates after withdrawal.
    for embedding in student.face_embeddings:
        embedding.is_active = False

    audit_action = "withdrawn"

    audit_record = BiometricConsent(
        person_id=student.id,
        admin_id=admin.id,
        action=audit_action,
    )

    try:
        db.add(audit_record)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Consent decision recorded successfully.",
        "student_id": student.id,
        "consent": student.biometric_consent,
        "action": audit_action,
    }

# ==========================================
# 5. GET REGISTERED STUDENTS
# ==========================================
@router.get(
    "/",
    response_model=list[PersonResponse],
)
def get_students(
    db: Session = Depends(get_db),
):
    students = (
        db.query(Person)
        .filter(Person.person_type == "student")
        .order_by(Person.id.desc())
        .all()
    )

    return students
