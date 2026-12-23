from fastapi import status

from app.medical_record.enums import MedicalRecordTypes
from app.medical_record.tests import MedicalRecordAPITestCase, factories


class TestCertificateRecordApi(MedicalRecordAPITestCase):

    def test_create_medical_certificate_success(self):
        doctor, patient = factories.create_doctor_and_patient(self.db_session)
        payload = {
            "type": MedicalRecordTypes.MEDICAL_CERTIFICATE.value,
            "data": {
                "doctor_id": str(doctor.public_id),
                "patient_id": str(patient.public_id),
                "purpose": "Atestado médico de repouso",
                "period_of_leave": "3 dias",
            },
        }
        response = self.test_client.post("/api/v1/medical-records/", json=payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("medical_record_public_id", response.json())
        self.assert_record_integrity(response.json()["medical_record_public_id"])
        self.assertIn("medical_certificate", response.json())
