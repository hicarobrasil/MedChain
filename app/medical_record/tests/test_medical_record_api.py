from fastapi import status

from app.medical_record.enums import MedicalRecordTypes
from app.medical_record.tests import MedicalRecordAPITestCase, factories


class TestMedicalRecordAPI(MedicalRecordAPITestCase):

    def test_create_medical_record_success(self):
        doctor, patient = factories.create_doctor_and_patient(self.db_session)
        payload = {
            "type": MedicalRecordTypes.CONSULTATION.value,
            "data": {
                "doctor_id": str(doctor.public_id),
                "patient_id": str(patient.public_id),
                "chief_complaint": "Dor de cabeça",
                "history_of_present_illness": "Começou ontem",
                "diagnosis": "Enxaqueca",
                "treatment_plan": "Descanso e medicação",
            },
        }
        response = self.test_client.post("/api/v1/medical-records/", json=payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("medical_record_public_id", response.json())
        self.assert_record_integrity(response.json()["medical_record_public_id"])

    def test_list_all_medical_records_success(self):
        response = self.test_client.get("/api/v1/medical-records/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("consultations", response.json())
        self.assertIn("diagnostics", response.json())
        self.assertIn("medical_certificates", response.json())

    def test_list_medical_records_by_type_success(self):
        response = self.test_client.get(
            f"/api/v1/medical-records/?type={MedicalRecordTypes.CONSULTATION.value}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(isinstance(response.json(), list))
