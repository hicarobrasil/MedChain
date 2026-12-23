from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

from app.auth import UserRole, get_user
from app.main import app
from app.medical_record.tests import MedicalRecordAPITestCase, factories
from app.models.diagnostic import DiagnosticModel
from app.models.medical_record import MedicalRecordModel


class TestVerifyIntegrity(MedicalRecordAPITestCase):
    def setUp(self):
        super().setUp()
        doctor, patient = factories.create_doctor_and_patient(self.db_session)
        self.record = MedicalRecordModel(
            doctor_id=doctor.public_id,
            patient_id=patient.public_id,
            diagnostic=DiagnosticModel(
                description="Exame", issue_date=datetime(2026, 1, 1), result="Normal"
            ),
        )
        self.db_session.add(self.record)
        self.db_session.commit()
        self.url = f"/api/v1/medical-records/{self.record.public_id}/verify/"

    def assert_status(self, expected):
        response = self.test_client.post(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], expected)
        self.assertFalse(response.json()["valid"])

    def test_pending(self):
        self.assert_status("pending")
        self.storage.hash_file.assert_not_called()

    def test_local_only(self):
        self.record.hash = "local"
        self.db_session.commit()
        self.storage.hash_file.side_effect = None
        self.storage.hash_file.return_value = "local"
        self.assert_status("local_only")
        self.storage.verify_file.assert_not_called()

    def test_chain_mismatch(self):
        self.record.hash = "local"
        self.record.blockchain_tx_id = "tx"
        self.db_session.commit()
        self.storage.hash_file.side_effect = None
        self.storage.hash_file.return_value = "local"
        self.storage.verify_file.return_value = False
        self.assert_status("chain_mismatch")

    def test_different_content(self):
        self.record.hash = "different"
        self.record.blockchain_tx_id = "tx"
        self.db_session.commit()
        self.assert_status("invalid")

    def test_missing_record(self):
        response = self.test_client.post(f"/api/v1/medical-records/{uuid4()}/verify/")
        self.assertEqual(response.status_code, 404)

    def test_unrelated_user(self):
        user = SimpleNamespace(email="other@example.org")
        app.dependency_overrides[get_user] = lambda: user
        for role in (UserRole.PATIENT, UserRole.DOCTOR):
            with self.subTest(role=role):
                user.role = role
                self.assertEqual(self.test_client.post(self.url).status_code, 403)
        self.storage.hash_file.assert_not_called()

    def test_record_details(self):
        response = self.test_client.get(
            f"/api/v1/medical-records/{self.record.public_id}/"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["diagnostic"]["description"], "Exame")
        self.assertEqual(data["doctor"]["public_id"], str(self.record.doctor_id))
        self.assertEqual(data["patient"]["public_id"], str(self.record.patient_id))
        self.assertEqual(
            self.test_client.get(f"/api/v1/medical-records/{uuid4()}/").status_code, 404
        )

    def test_filter_by_type_and_doctor(self):
        url = "/api/v1/medical-records/"
        for kind, count in (
            ("diagnostic", 1),
            ("medical_certificate", 0),
            ("consultation", 0),
        ):
            with self.subTest(kind=kind):
                response = self.test_client.get(
                    url, params={"type": kind, "doctor_id": str(self.record.doctor_id)}
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.json()), count)
        response = self.test_client.get(url, params={"doctor_id": str(uuid4())})
        self.assertEqual(response.json()["diagnostics"], [])

    def test_record_owner(self):
        url = "/api/v1/medical-records/"
        for role, email in (
            (UserRole.DOCTOR, "doc@test.com"),
            (UserRole.PATIENT, "pat@test.com"),
        ):
            with self.subTest(role=role):
                user = SimpleNamespace(role=role, email=email)
                app.dependency_overrides[get_user] = lambda: user
                self.assertEqual(
                    self.test_client.get(
                        url + str(self.record.public_id) + "/"
                    ).status_code,
                    200,
                )
                records = self.test_client.get(url).json()["diagnostics"]
                self.assertEqual([r["description"] for r in records], ["Exame"])
                if role == UserRole.DOCTOR:
                    self.assertEqual(
                        self.test_client.get(
                            url, params={"doctor_id": str(uuid4())}
                        ).status_code,
                        403,
                    )
                user.email = "unknown@example.org"
                self.assertEqual(self.test_client.get(url).status_code, 403)
                self.assertEqual(
                    self.test_client.get(
                        url + str(self.record.public_id) + "/"
                    ).status_code,
                    403,
                )

    def test_verification_service_unavailable(self):
        self.record.hash = "local"
        self.db_session.commit()
        self.storage.hash_file.side_effect = RuntimeError("internal detail")
        response = self.test_client.post(self.url)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("internal detail", response.text)

    def test_record_missing_type(self):
        record = MedicalRecordModel(
            doctor_id=self.record.doctor_id,
            patient_id=self.record.patient_id,
            hash="orphan",
        )
        self.db_session.add(record)
        self.db_session.commit()
        response = self.test_client.post(
            f"/api/v1/medical-records/{record.public_id}/verify/"
        )
        self.assertEqual(response.status_code, 400)
        self.storage.verify_file.assert_not_called()
