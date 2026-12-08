from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


# ==========================================
# 1. PEOPLE
# ==========================================
class Person(Base):
    __tablename__ = "people"
    __table_args__ = (
        CheckConstraint(
            "person_type IN ('student', 'employee')",
            name="check_person_type",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    person_code = Column(String(50), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    person_type = Column(String(20), nullable=False)
    department = Column(String(100), nullable=True)
    class_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    biometric_consent = Column(Boolean, default=False, nullable=False)
    consent_recorded_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    face_embeddings = relationship(
        "FaceEmbedding",
        back_populates="person",
        cascade="all, delete-orphan",
    )
    attendance_records = relationship(
        "Attendance",
        back_populates="person",
        cascade="all, delete-orphan",
    )


# ==========================================
# 2. FACE EMBEDDINGS
# ==========================================
class FaceEmbedding(Base):
    __tablename__ = "face_embeddings"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(
        Integer,
        ForeignKey("people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    encrypted_embedding = Column(LargeBinary, nullable=False)
    model_name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    is_active = Column(Boolean, default=True, nullable=False)

    person = relationship(
        "Person",
        back_populates="face_embeddings",
    )


# ==========================================
# 3. ATTENDANCE
# ==========================================
class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint(
            "person_id",
            "attendance_date",
            name="uq_attendance_person_date",
        ),
        CheckConstraint(
            "status IN ('Present', 'Absent')",
            name="check_attendance_status",
        ),
        CheckConstraint(
            "source IN ('automatic', 'manual')",
            name="check_attendance_source",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(
        Integer,
        ForeignKey("people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attendance_date = Column(Date, nullable=False)
    check_in_time = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="Present")
    source = Column(String(20), nullable=False, default="automatic")
    admin_id = Column(
        Integer,
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    person = relationship("Person", back_populates="attendance_records")
    admin = relationship("Admin", back_populates="attendance_corrections")


# ==========================================
# 4. ADMINS
# ==========================================
class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), nullable=False, unique=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    attendance_corrections = relationship(
        "Attendance",
        back_populates="admin",
    )


# ==========================================
# 5. BIOMETRIC CONSENT AUDIT HISTORY
# ==========================================
class BiometricConsent(Base):
    __tablename__ = "biometric_consents"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(
        Integer,
        ForeignKey("people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    admin_id = Column(
        Integer,
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    action = Column(String(20), nullable=False)
    authorization_reference = Column(String(100), nullable=True)
    consent_version = Column(String(30), nullable=True)
    recorded_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "action IN ('granted', 'withdrawn')",
            name="check_biometric_consent_action",
        ),
    )
