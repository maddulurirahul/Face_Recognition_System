import os
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

import numpy as np
from cryptography.fernet import Fernet
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Attendance, FaceEmbedding, Person
from app.security import get_current_admin
from app.services.embedding_security import encrypt_embedding
from app.services.enrollment_service import (
    enrollment_is_enabled,
    store_encrypted_embedding,
)
from app.services.face_embedding_service import MODEL_NAME
from app.services.face_matching_workflow import (
    run_synthetic_face_matching_attendance_test,
    run_synthetic_face_matching_test,
)


class FaceMatchingWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()
        self.fernet = Fernet(Fernet.generate_key())
        self.encryption_patch = patch(
            "app.services.embedding_security.get_encryption_service",
            return_value=self.fernet,
        )
        self.encryption_patch.start()
        self.addCleanup(self.encryption_patch.stop)

        self.student = Person(
            person_code="SYNTHETIC-TEST-001",
            full_name="Synthetic Test Student",
            person_type="student",
            is_active=True,
            biometric_consent=True,
            consent_recorded_at=datetime.now(timezone.utc),
        )
        self.session.add(self.student)
        self.session.commit()
        self.session.refresh(self.student)
        self.image = np.zeros((128, 128, 3), dtype=np.uint8)
        self.detections = [
            {"x": 24, "y": 24, "width": 80, "height": 80}
        ]

    def add_embedding(self, vector, *, active=True, encrypted=None, model=MODEL_NAME):
        if encrypted is None:
            encrypted = encrypt_embedding(
                np.asarray(vector, dtype=np.float32).tobytes()
            )
        record = FaceEmbedding(
            person_id=self.student.id,
            encrypted_embedding=encrypted,
            model_name=model,
            is_active=active,
        )
        self.session.add(record)
        self.session.commit()
        return record

    def run_workflow(self, enrolled_vector, probe_vector, detections=None):
        self.add_embedding(enrolled_vector)
        detected_faces = self.detections if detections is None else detections

        with (
            patch.dict(
                os.environ,
                {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
            ),
            patch(
                "app.services.face_crop_service.detect_faces",
                return_value=detected_faces,
            ),
            patch(
                "app.services.face_embedding_service.DeepFace.represent",
                return_value=[
                    {"embedding": np.asarray(probe_vector).tolist()}
                ],
            ) as represent,
        ):
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                self.image,
            )

        return result, represent

    def test_identical_synthetic_embeddings_return_test_match(self):
        vector = np.arange(1, 513, dtype=np.float32)
        with self.assertNoLogs("app.services.face_matching_workflow"):
            result, represent = self.run_workflow(vector, vector)

        self.assertEqual(result["status"], "synthetic_test_match")
        self.assertEqual(result["face_status"], "face_detected")
        self.assertEqual(result["matching_status"], "synthetic_test_match")
        self.assertTrue(result["synthetic_test"])
        self.assertIn("not a student identity result", result["message"])
        self.assertNotIn("student_id", result)
        self.assertNotIn("embedding", result)
        self.assertNotIn("full_name", result)
        self.assertNotIn(self.student.person_code, repr(result))
        self.assertNotIn(self.student.full_name, repr(result))
        self.assertNotIn(repr(vector.tolist()), repr(result))
        encrypted = (
            self.session.query(FaceEmbedding)
            .filter(FaceEmbedding.person_id == self.student.id)
            .one()
            .encrypted_embedding
        )
        self.assertNotIn(encrypted.decode("ascii"), repr(result))
        self.assertEqual(represent.call_args.kwargs["model_name"], "ArcFace")

    def test_synthetic_student_code_is_required_before_face_processing(self):
        ordinary_student = Person(
            person_code="STUDENT-001",
            full_name="Synthetic Test Student",
            person_type="student",
            is_active=True,
            biometric_consent=True,
            consent_recorded_at=datetime.now(timezone.utc),
        )
        self.session.add(ordinary_student)
        self.session.commit()

        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
        ), patch(
            "app.services.face_crop_service.detect_faces"
        ) as detector, patch(
            "app.services.face_embedding_service.DeepFace.represent"
        ) as represent:
            result = run_synthetic_face_matching_test(
                self.session,
                ordinary_student.id,
                self.image,
            )

        self.assertEqual(result["status"], "matching_unavailable")
        detector.assert_not_called()
        represent.assert_not_called()

    def test_synthetic_code_does_not_authorize_employee_record(self):
        employee = Person(
            person_code="SYNTHETIC-TEST-EMPLOYEE",
            full_name="Synthetic Test Employee",
            person_type="employee",
            is_active=True,
            biometric_consent=True,
            consent_recorded_at=datetime.now(timezone.utc),
        )
        self.session.add(employee)
        self.session.commit()

        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
        ), patch(
            "app.services.face_crop_service.detect_faces"
        ) as detector, patch(
            "app.services.face_embedding_service.DeepFace.represent"
        ) as represent:
            result = run_synthetic_face_matching_test(
                self.session,
                employee.id,
                self.image,
            )

        self.assertEqual(result["status"], "consent_unavailable")
        detector.assert_not_called()
        represent.assert_not_called()

    def test_orthogonal_synthetic_embeddings_return_no_match(self):
        enrolled = np.zeros(512, dtype=np.float32)
        probe = np.zeros(512, dtype=np.float32)
        enrolled[0] = 1
        probe[1] = 1

        result, _ = self.run_workflow(enrolled, probe)

        self.assertEqual(result["status"], "no_match")
        self.assertEqual(result["matching_status"], "no_match")

    def test_synthetic_match_records_automatic_attendance(self):
        vector = np.arange(1, 513, dtype=np.float32)
        self.add_embedding(vector)

        with (
            patch.dict(
                os.environ,
                {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
            ),
            patch(
                "app.services.face_crop_service.detect_faces",
                return_value=self.detections,
            ),
            patch(
                "app.services.face_embedding_service.DeepFace.represent",
                return_value=[{"embedding": vector.tolist()}],
            ),
        ):
            result = run_synthetic_face_matching_attendance_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "synthetic_test_match")
        self.assertEqual(result["attendance_status"], "recorded")
        records = (
            self.session.query(Attendance)
            .filter(Attendance.person_id == self.student.id)
            .all()
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].source, "automatic")

        from app.routes.reports_routes import get_report_summary

        summary = get_report_summary(
            start_date=None,
            end_date=None,
            db=self.session,
        )
        self.assertEqual(summary["total_records"], 1)
        self.assertEqual(summary["present_count"], 1)
        self.assertEqual(summary["by_source"]["automatic"], 1)

    def test_synthetic_no_match_does_not_create_attendance(self):
        enrolled = np.zeros(512, dtype=np.float32)
        probe = np.zeros(512, dtype=np.float32)
        enrolled[0] = 1
        probe[1] = 1
        self.add_embedding(enrolled)

        with (
            patch.dict(
                os.environ,
                {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
            ),
            patch(
                "app.services.face_crop_service.detect_faces",
                return_value=self.detections,
            ),
            patch(
                "app.services.face_embedding_service.DeepFace.represent",
                return_value=[{"embedding": probe.tolist()}],
            ),
        ):
            result = run_synthetic_face_matching_attendance_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "no_match")
        self.assertEqual(result["attendance_status"], "not_attempted")
        self.assertEqual(self.session.query(Attendance).count(), 0)

    def test_withdrawn_consent_before_attendance_prevents_recording(self):
        vector = np.arange(1, 513, dtype=np.float32)
        self.add_embedding(vector)
        from app.services.attendance_service import create_attendance

        def withdraw_consent_then_create(*args, **kwargs):
            self.student.biometric_consent = False
            self.student.consent_recorded_at = None
            self.session.commit()
            return create_attendance(*args, **kwargs)

        with (
            patch.dict(
                os.environ,
                {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
            ),
            patch(
                "app.services.face_crop_service.detect_faces",
                return_value=self.detections,
            ),
            patch(
                "app.services.face_embedding_service.DeepFace.represent",
                return_value=[{"embedding": vector.tolist()}],
            ),
            patch(
                "app.services.face_matching_workflow.create_attendance",
                side_effect=withdraw_consent_then_create,
            ),
        ):
            result = run_synthetic_face_matching_attendance_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "synthetic_test_match")
        self.assertEqual(result["attendance_status"], "not_recorded")
        self.assertEqual(self.session.query(Attendance).count(), 0)

    def test_duplicate_synthetic_attendance_is_not_created_twice(self):
        vector = np.arange(1, 513, dtype=np.float32)
        self.add_embedding(vector)

        with (
            patch.dict(
                os.environ,
                {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
            ),
            patch(
                "app.services.face_crop_service.detect_faces",
                return_value=self.detections,
            ),
            patch(
                "app.services.face_embedding_service.DeepFace.represent",
                return_value=[{"embedding": vector.tolist()}],
            ),
        ):
            first = run_synthetic_face_matching_attendance_test(
                self.session,
                self.student.id,
                self.image,
            )
            second = run_synthetic_face_matching_attendance_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(first["attendance_status"], "recorded")
        self.assertEqual(second["attendance_status"], "already_recorded")
        self.assertEqual(self.session.query(Attendance).count(), 1)

    def test_invalid_embedding_dimensions_make_matching_unavailable(self):
        enrolled = np.ones(512, dtype=np.float32)
        probe = np.ones(128, dtype=np.float32)

        result, _ = self.run_workflow(enrolled, probe)

        self.assertEqual(result["status"], "matching_unavailable")
        self.assertEqual(result["face_status"], "face_detected")

    def test_missing_active_encrypted_embedding_makes_matching_unavailable(self):
        self.add_embedding(np.ones(512, dtype=np.float32), active=False)

        with (
            patch.dict(
                os.environ,
                {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
            ),
            patch(
                "app.services.face_crop_service.detect_faces",
                return_value=self.detections,
            ),
            patch(
                "app.services.face_embedding_service.DeepFace.represent"
            ) as represent,
        ):
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "matching_unavailable")
        self.assertIn("No active", result["message"])
        represent.assert_not_called()

    def test_decryption_failure_makes_matching_unavailable(self):
        invalid_ciphertext = b"not-a-valid-fernet-token"
        self.add_embedding(
            np.ones(512, dtype=np.float32),
            encrypted=invalid_ciphertext,
        )

        result, _ = self.run_workflow(
            np.ones(512, dtype=np.float32),
            np.ones(512, dtype=np.float32),
        )

        self.assertEqual(result["status"], "matching_unavailable")
        self.assertNotIn("fernet", result["message"].lower())
        self.assertNotIn(invalid_ciphertext.decode("ascii"), repr(result))

    def test_inactive_student_is_not_authorized(self):
        self.student.is_active = False
        self.session.commit()

        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
        ), patch(
            "app.services.face_crop_service.detect_faces"
        ) as detector:
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "consent_unavailable")
        detector.assert_not_called()

    def test_missing_consent_is_not_authorized(self):
        self.student.biometric_consent = False
        self.student.consent_recorded_at = None
        self.session.commit()

        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
        ):
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "consent_unavailable")

    def test_withdrawn_consent_blocks_matching(self):
        self.student.biometric_consent = False
        self.student.consent_recorded_at = None
        self.add_embedding(np.ones(512, dtype=np.float32))
        self.session.commit()

        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
        ), patch(
            "app.services.face_crop_service.detect_faces"
        ) as detector:
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "consent_unavailable")
        detector.assert_not_called()

    def test_enrollment_remains_disabled(self):
        for configured_values in (
            {},
            {"BIOMETRIC_ENROLLMENT_ENABLED": "true"},
        ):
            with self.subTest(configured_values=configured_values):
                with patch.dict(
                    os.environ,
                    configured_values,
                    clear=True,
                ):
                    self.assertFalse(enrollment_is_enabled())
                    with self.assertRaises(PermissionError):
                        store_encrypted_embedding(
                            self.session,
                            self.student.id,
                            b"synthetic-only-test-payload",
                        )

    def test_unauthorized_jwt_is_rejected_and_no_match_route_exists(self):
        with self.assertRaises(HTTPException) as raised:
            get_current_admin(token="invalid-token", db=Mock())
        self.assertEqual(raised.exception.status_code, 401)

        import main

        paths = main.app.openapi()["paths"]
        self.assertNotIn("/api/face-matching/match", paths)
        self.assertFalse(
            any(
                "match" in path.lower() or "embedding" in path.lower()
                for path in paths
            )
        )
        self.assertTrue(
            paths["/api/face-detection/detect"]["post"].get("security")
        )

    def test_existing_application_routes_remain_registered_and_protected(self):
        import main

        paths = main.app.openapi()["paths"]
        expected = {
            "/api/face-detection/detect": "post",
            "/api/people/": "get",
            "/api/attendance/": "get",
            "/api/reports/summary": "get",
        }
        for path, method in expected.items():
            with self.subTest(path=path):
                self.assertIn(path, paths)
                self.assertTrue(paths[path][method].get("security"))

        self.assertIn("/api/auth/login", paths)
        self.assertFalse(paths["/api/auth/login"]["post"].get("security"))
        for path, operations in paths.items():
            if not path.startswith("/api/") or path in {
                "/api/auth/login",
                "/api/health",
            }:
                continue
            for operation in operations.values():
                if isinstance(operation, dict) and "responses" in operation:
                    with self.subTest(path=path):
                        self.assertTrue(operation.get("security"))

    def test_real_image_data_is_rejected_before_processing(self):
        real_like_image = np.full((128, 128, 3), 127, dtype=np.uint8)

        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
        ), patch(
            "app.services.face_crop_service.detect_faces"
        ) as detector:
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                real_like_image,
            )

        self.assertEqual(result["status"], "invalid_input")
        detector.assert_not_called()

    def test_invalid_image_is_rejected(self):
        invalid_image = np.zeros((32, 32, 3), dtype=np.uint8)

        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "true"},
        ):
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                invalid_image,
            )

        self.assertEqual(result["status"], "invalid_input")

    def test_no_face_is_reported_without_matching(self):
        result, represent = self.run_workflow(
            np.ones(512, dtype=np.float32),
            np.ones(512, dtype=np.float32),
            detections=[],
        )

        self.assertEqual(result["status"], "no_face")
        self.assertEqual(result["face_status"], "no_face")
        represent.assert_not_called()

    def test_multiple_faces_are_rejected_without_matching(self):
        multiple_faces = self.detections * 2
        result, represent = self.run_workflow(
            np.ones(512, dtype=np.float32),
            np.ones(512, dtype=np.float32),
            detections=multiple_faces,
        )

        self.assertEqual(result["status"], "multiple_faces")
        self.assertEqual(result["face_status"], "multiple_faces")
        represent.assert_not_called()

    def test_synthetic_matching_is_unavailable_by_default(self):
        with patch.dict(os.environ, {}, clear=True), patch(
            "app.services.face_crop_service.detect_faces"
        ) as detector, patch(
            "app.services.face_embedding_service.DeepFace.represent"
        ) as represent:
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "matching_unavailable")
        detector.assert_not_called()
        represent.assert_not_called()

    def test_explicitly_disabled_synthetic_matching_stays_unavailable(self):
        with patch.dict(
            os.environ,
            {"BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED": "false"},
        ), patch(
            "app.services.face_crop_service.detect_faces"
        ) as detector:
            result = run_synthetic_face_matching_test(
                self.session,
                self.student.id,
                self.image,
            )

        self.assertEqual(result["status"], "matching_unavailable")
        detector.assert_not_called()

    def tearDown(self):
        self.session.rollback()
        self.session.close()
        self.engine.dispose()


if __name__ == "__main__":
    unittest.main()
