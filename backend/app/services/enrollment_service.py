from sqlalchemy.orm import Session

from app.models import FaceEmbedding
from app.services.consent_service import get_authorized_student
from app.services.face_embedding_service import (
    MODEL_NAME,
    decrypt_embedding_vector,
)

def enrollment_is_enabled() -> bool:
    """Real student enrollment remains blocked pending separate authorization."""
    return False

def store_encrypted_embedding(
    db: Session,
    student_id: int,
    encrypted_embedding: bytes,
    model_name: str = MODEL_NAME,
) -> FaceEmbedding:
    """
    Keep the persistence path prepared, but fail closed until a separately
    reviewed authorization gate is implemented.
    """

    if not enrollment_is_enabled():
        raise PermissionError("Biometric enrollment is currently disabled.")

    student = get_authorized_student(db, student_id)

    if model_name != MODEL_NAME:
        raise ValueError("Unsupported face embedding model.")

    if not isinstance(encrypted_embedding, bytes) or not encrypted_embedding:
        raise ValueError("Encrypted embedding is required.")

    vector = decrypt_embedding_vector(encrypted_embedding)

    if vector.shape != (512,):
        raise ValueError("Invalid ArcFace embedding dimensions.")

    record = FaceEmbedding(
        person_id=student.id,
        encrypted_embedding=encrypted_embedding,
        model_name=model_name,
        is_active=True,
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        raise

    return record
