from uuid import uuid4

from app.auth.utils import create_access_token
from app.medical_record.tests.factories import create_doctor_and_patient
from app.models.medical_record import MedicalRecordModel
from app.tests import MedChainAPITestCase


class TestCreatePermissions(MedChainAPITestCase):
    def setUp(self):
        super().setUp()
        self.doctor, self.patient = create_doctor_and_patient(self.db_session)
        self.ids = dict(
            doctor_id=str(self.doctor.public_id), patient_id=str(self.patient.public_id)
        )

    def assert_rejected(self, data, status, role="admin", email="admin@example.org"):
        token = create_access_token(
            {"role": role, "email": email, "user_uid": str(uuid4())}
        )
        response = self.test_client.post(
            "/api/v1/medical-records/",
            headers={"Authorization": f"Bearer {token}"},
            json={"type": "diagnostic", "data": data},
        )
        self.assertEqual(response.status_code, status)
        self.assertEqual(self.db_session.query(MedicalRecordModel).count(), 0)

    def test_invalid_identifiers(self):
        self.assert_rejected({}, 400)
        for field in self.ids:
            with self.subTest(field=field):
                self.assert_rejected({**self.ids, field: "invalido"}, 400)
                self.assert_rejected({**self.ids, field: str(uuid4())}, 404)

    def test_patient_cannot_create(self):
        self.assert_rejected(self.ids, 403, "patient", self.patient.user.email)

    def test_doctor_must_be_linked(self):
        self.assert_rejected(self.ids, 403, "doctor", self.doctor.user.email)
        self.assert_rejected(self.ids, 403, "doctor", "other@example.org")
