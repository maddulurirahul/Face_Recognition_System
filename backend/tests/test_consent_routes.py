import unittest
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Admin, BiometricConsent, FaceEmbedding, Person
from app.routes.people_routes import ConsentRequest, record_biometric_consent


class ConsentRouteTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()

        self.admin = Admin(
            username="synthetic-admin",
            email="synthetic-admin@example.invalid",
            hashed_password="synthetic-password-hash",
        )
        self.student = Person(
            person_code="CONSENT-SYNTHETIC-001",
            full_name="Synthetic Consent Student",
            person_type="student",
            is_active=True,
            biometric_consent=False,
        )
        self.session.add_all([self.admin, self.student])
        self.session.commit()
        self.session.refresh(self.admin)
        self.session.refresh(self.student)

    def tearDown(self):
        self.session.rollback()
        self.session.close()
        self.engine.dispose()

    def test_consent_grant_fails_closed_without_verifier(self):
        request = ConsentRequest(
            action="grant",
            authorization_confirmed=True,
            authorization_reference="synthetic-reference",
            consent_version="synthetic-v1",
        )

        with self.assertRaises(HTTPException) as unavailable:
            record_biometric_consent(
                self.student.id,
                request,
                self.session,
                self.admin,
            )

        self.assertEqual(unavailable.exception.status_code, 503)
        self.session.refresh(self.student)
        self.assertFalse(self.student.biometric_consent)
        self.assertEqual(self.session.query(BiometricConsent).count(), 0)

    def test_withdrawal_remains_available_and_disables_embeddings(self):
        self.student.biometric_consent = True
        self.student.consent_recorded_at = datetime.now(timezone.utc)
        embedding = FaceEmbedding(
            person_id=self.student.id,
            encrypted_embedding=b"synthetic-encrypted-placeholder",
            model_name="synthetic-test-model",
            is_active=True,
        )
        self.session.add(embedding)
        self.session.commit()

        response = record_biometric_consent(
            self.student.id,
            ConsentRequest(action="withdraw"),
            self.session,
            self.admin,
        )

        self.session.refresh(self.student)
        self.session.refresh(embedding)
        audit = self.session.query(BiometricConsent).one()
        self.assertFalse(self.student.biometric_consent)
        self.assertIsNone(self.student.consent_recorded_at)
        self.assertFalse(embedding.is_active)
        self.assertEqual(audit.action, "withdrawn")
        self.assertEqual(response["action"], "withdrawn")


if __name__ == "__main__":
    unittest.main()
