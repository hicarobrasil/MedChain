from fastapi import status

from app.medical_record.enums import MedicalRecordTypes
from app.medical_record.tests import MedicalRecordAPITestCase, factories


class TestConsultationRecordApi(MedicalRecordAPITestCase):

    def test_create_consultation_with_prescription_success(self):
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
                "prescription": {
                    "items": [
                        {
                            "medication_name": "Paracetamol",
                            "dosage": "500mg",
                            "frequency": "8/8 horas",
                            "treatment_duration": "3 dias",
                        }
                    ]
                },
            },
        }
        response = self.test_client.post("/api/v1/medical-records/", json=payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("medical_record_public_id", response.json())
        self.assert_record_integrity(response.json()["medical_record_public_id"])
        self.assertIn("consultation", response.json())
        self.assertIsNot(response.json()["consultation"]["prescription"], None)
        self.assertEqual(len(response.json()["consultation"]["prescription"]), 1)
