from datetime import datetime
from uuid import uuid4

from app.auth.access import ensure_doctor_patient_link
from app.auth.utils import create_access_token
from app.medical_record.tests.factories import create_doctor_and_patient
from app.models.diagnostic import DiagnosticModel
from app.models.medical_record import MedicalRecordModel
from app.tests import MedChainAPITestCase


class TestDashboard(MedChainAPITestCase):
    def setUp(self):
        super().setUp()
        self.doctor, self.patient = create_doctor_and_patient(self.db_session)
        self.url = f"/api/v1/doctors/{self.doctor.public_id}/"
        self.login("doctor", self.doctor.user.email)

    def login(self, role, email):
        token = create_access_token(
            {"role": role, "email": email, "user_uid": str(uuid4())}
        )
        self.test_client.headers["Authorization"] = f"Bearer {token}"

    def test_empty_dashboard(self):
        self.assertEqual(self.test_client.get(self.url + "patients").json(), [])
        self.assertEqual(self.test_client.get("/api/v1/patients/").json(), [])
        self.assertEqual(
            self.test_client.get(self.url + "dashboard-stats").json()["patients"], 0
        )

    def test_patient_link_and_record_counted_once(self):
        for _ in range(2):
            ensure_doctor_patient_link(
                self.db_session, self.doctor.public_id, self.patient.public_id
            )
        record = MedicalRecordModel(
            doctor_id=self.doctor.public_id,
            patient_id=self.patient.public_id,
            diagnostic=DiagnosticModel(
                description="Exame", issue_date=datetime(2025, 1, 1)
            ),
        )
        self.db_session.add(record)
        self.db_session.commit()
        stats = self.test_client.get(self.url + "dashboard-stats")
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(
            stats.json(),
            dict(
                patients=1,
                medical_records=1,
                consultations=0,
                diagnostics=1,
                certificates=0,
            ),
        )
        for url in (self.url + "patients", "/api/v1/patients/"):
            response = self.test_client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                [item["email"] for item in response.json()], [self.patient.user.email]
            )

    def test_other_doctor(self):
        self.login("doctor", "other@example.org")
        for url in (
            self.url + "patients",
            self.url + "dashboard-stats",
            f"/api/v1/patients/{self.patient.public_id}/",
        ):
            self.assertEqual(self.test_client.get(url).status_code, 403)
        self.assertEqual(self.test_client.get("/api/v1/patients/").json(), [])

    def test_patient_cannot_view_dashboard(self):
        self.login("patient", self.patient.user.email)
        for url in (
            self.url + "patients",
            self.url + "dashboard-stats",
            "/api/v1/patients/",
            f"/api/v1/patients/{self.patient.public_id}/",
        ):
            self.assertEqual(self.test_client.get(url).status_code, 403)

    def test_admin_lookup(self):
        self.login("admin", "admin@example.org")
        self.assertEqual(len(self.test_client.get("/api/v1/patients/").json()), 1)
        self.assertEqual(
            self.test_client.get(self.url + "dashboard-stats").status_code, 200
        )
        for url in (
            f"/api/v1/patients/{uuid4()}/",
            f"/api/v1/doctors/{uuid4()}/patients",
            f"/api/v1/doctors/{uuid4()}/dashboard-stats",
        ):
            self.assertEqual(self.test_client.get(url).status_code, 404)

    def test_invalid_session(self):
        for token in ("Bearer invalid", "Bearer ", ""):
            self.test_client.headers["Authorization"] = token
            self.assertEqual(
                self.test_client.get(self.url + "patients").status_code, 401
            )
