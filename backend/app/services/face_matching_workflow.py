import os
from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import FaceEmbedding
from app.services.attendance_service import (
    AttendanceConsentUnavailableError,
    AttendanceStudentInactiveError,
    AttendanceStudentNotFoundError,
    DuplicateAttendanceError,
    create_attendance,
)
from app.services.consent_service import (
    get_active_embeddings,
    get_authorized_student,
)
from app.services.face_crop_service import detect_and_crop_face
from app.services.face_embedding_service import (
    MODEL_NAME,
    decrypt_embedding_vector,
    generate_encrypted_embedding,
)
from app.services.face_matching_service import calculate_cosine_similarity

SYNTHETIC_TEST_STUDENT_PREFIX = "SYNTHETIC-TEST-"
SYNTHETIC_MATCH_THRESHOLD = 0.999999
SYNTHETIC_IMAGE_SIZE = 128

WorkflowStatus = Literal[
    "invalid_input",
    "face_detected",
    "no_face",
    "multiple_faces",
    "synthetic_test_match",
    "no_match",
    "matching_unavailable",
    "consent_unavailable",
]
FaceStatus = Literal[
    "not_processed",
    "face_detected",
    "no_face",
    "multiple_faces",
]
MatchStatus = Literal[
    "not_attempted",
    "synthetic_test_match",
    "no_match",
    "matching_unavailable",
    "consent_unavailable",
]


@dataclass(frozen=True)
class FaceMatchingWorkflowResult:
    status: WorkflowStatus
    face_status: FaceStatus
    matching_status: MatchStatus
    synthetic_test: bool
    message: str

    def to_dict(self) -> dict[str, str | bool]:
        return asdict(self)


def _result(
    status: WorkflowStatus,
    face_status: FaceStatus,
    matching_status: MatchStatus,
    message: str,
) -> dict[str, str | bool]:
    return FaceMatchingWorkflowResult(
        status=status,
        face_status=face_status,
        matching_status=matching_status,
        synthetic_test=True,
        message=message,
    ).to_dict()


def _synthetic_matching_is_enabled() -> bool:
    return os.getenv(
        "BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED", "false"
    ).strip().lower() == "true"


def _is_synthetic_test_image(image: object) -> bool:
    return bool(
        isinstance(image, np.ndarray)
        and image.dtype == np.uint8
        and image.shape == (
            SYNTHETIC_IMAGE_SIZE,
            SYNTHETIC_IMAGE_SIZE,
            3,
        )
        and not np.any(image)
    )


def run_synthetic_face_matching_test(
    db: Session,
    student_id: int,
    image: np.ndarray,
) -> dict[str, str | bool]:
    """Run a gated match test using only a blank synthetic image and test student."""
    if not _synthetic_matching_is_enabled():
        return _result(
            "matching_unavailable",
            "not_processed",
            "matching_unavailable",
            "Synthetic matching tests are disabled.",
        )

    if not isinstance(student_id, int) or student_id <= 0:
        return _result(
            "invalid_input",
            "not_processed",
            "not_attempted",
            "A valid synthetic test student is required.",
        )

    if not _is_synthetic_test_image(image):
        return _result(
            "invalid_input",
            "not_processed",
            "not_attempted",
            "Only a blank synthetic test image is accepted.",
        )

    try:
        student = get_authorized_student(db, student_id)
    except PermissionError:
        return _result(
            "consent_unavailable",
            "not_processed",
            "consent_unavailable",
            "An active, consent-authorized synthetic test student is required.",
        )
    except SQLAlchemyError:
        return _result(
            "matching_unavailable",
            "not_processed",
            "matching_unavailable",
            "Synthetic matching is unavailable.",
        )

    if not student.person_code.startswith(SYNTHETIC_TEST_STUDENT_PREFIX):
        return _result(
            "matching_unavailable",
            "not_processed",
            "matching_unavailable",
            "Matching is restricted to synthetic test student records.",
        )

    try:
        face_crop = detect_and_crop_face(image)
    except ValueError as exc:
        message = str(exc)
        if message == "No face detected.":
            return _result(
                "no_face",
                "no_face",
                "not_attempted",
                "No face was detected in the synthetic test input.",
            )
        if message == "Exactly one face must be present.":
            return _result(
                "multiple_faces",
                "multiple_faces",
                "not_attempted",
                "Multiple faces were detected; the test requires exactly one.",
            )
        return _result(
            "invalid_input",
            "not_processed",
            "not_attempted",
            "The synthetic test image could not be cropped.",
        )
    except (KeyError, TypeError):
        return _result(
            "invalid_input",
            "not_processed",
            "not_attempted",
            "The synthetic test image could not be cropped.",
        )

    try:
        embeddings = get_active_embeddings(db, student.id)
    except PermissionError:
        return _result(
            "consent_unavailable",
            "face_detected",
            "consent_unavailable",
            "Consent is no longer available for this synthetic test.",
        )
    except SQLAlchemyError:
        return _result(
            "matching_unavailable",
            "face_detected",
            "matching_unavailable",
            "Synthetic matching is unavailable.",
        )

    active_arcface_embeddings: list[FaceEmbedding] = [
        embedding
        for embedding in embeddings
        if embedding.is_active and embedding.model_name == MODEL_NAME
    ]
    if not active_arcface_embeddings:
        return _result(
            "matching_unavailable",
            "face_detected",
            "matching_unavailable",
            "No active synthetic ArcFace test template is available.",
        )

    try:
        probe_ciphertext = generate_encrypted_embedding(face_crop)
        probe_vector = decrypt_embedding_vector(probe_ciphertext)
        similarities = [
            calculate_cosine_similarity(
                probe_vector,
                decrypt_embedding_vector(embedding.encrypted_embedding),
            )
            for embedding in active_arcface_embeddings
        ]
    except (ValueError, RuntimeError, TypeError, OSError, IndexError):
        return _result(
            "matching_unavailable",
            "face_detected",
            "matching_unavailable",
            "Synthetic embedding matching is unavailable.",
        )

    if max(similarities) >= SYNTHETIC_MATCH_THRESHOLD:
        return _result(
            "synthetic_test_match",
            "face_detected",
            "synthetic_test_match",
            "Synthetic test vectors matched. This is not a student identity result.",
        )

    return _result(
        "no_match",
        "face_detected",
        "no_match",
        "No synthetic test template matched.",
    )


def run_synthetic_face_matching_attendance_test(
    db: Session,
    student_id: int,
    image: np.ndarray,
) -> dict[str, str | bool]:
    result = run_synthetic_face_matching_test(db, student_id, image)
    if result["status"] != "synthetic_test_match":
        return {
            **result,
            "attendance_status": "not_attempted",
            "attendance_message": (
                "Attendance was not recorded because synthetic matching "
                "did not succeed."
            ),
        }

    try:
        create_attendance(
            db,
            student_id,
            source="automatic",
            require_biometric_consent=True,
        )
    except DuplicateAttendanceError:
        return {
            **result,
            "attendance_status": "already_recorded",
            "attendance_message": (
                "Attendance was already recorded for this synthetic test student today."
            ),
        }
    except (
        AttendanceConsentUnavailableError,
        AttendanceStudentInactiveError,
        AttendanceStudentNotFoundError,
    ):
        return {
            **result,
            "attendance_status": "not_recorded",
            "attendance_message": (
                "Attendance was not recorded because student eligibility "
                "or consent is unavailable."
            ),
        }
    except SQLAlchemyError:
        return {
            **result,
            "attendance_status": "unavailable",
            "attendance_message": (
                "Synthetic test attendance could not be recorded."
            ),
        }

    return {
        **result,
        "attendance_status": "recorded",
        "attendance_message": (
            "Synthetic test attendance was recorded. This is not a real "
            "student attendance result."
        ),
    }
