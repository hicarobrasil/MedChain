from unittest import TestCase
import uuid

from faker import Faker

from app.models.address import AddressModel
from app.models.consultation import ConsultationModel
from app.models.diagnostic import DiagnosticModel
from app.models.doctor import DoctorModel
from app.models.file import FileModel
from app.models.login_record import User as LoginRecordModel
from app.models.medical_certificated import MedicalCertificatedModel
from app.models.medical_record import MedicalRecordModel
from app.models.patient import GenderEnum
from app.models.patient import PatientModel
from app.models.prescription import PrescriptionModel
from app.models.prescription_item import PrescriptionItemModel
from app.models.user import UserModel, StatusEnum

fake = Faker()


class TestAllModels(TestCase):

    def test_user_model_creation(self):
        user = UserModel(
            full_name=fake.name(),
            email=fake.email(),
            password=fake.password(),
            status=StatusEnum.ACTIVE,
        )
        self.assertIsNot(user.full_name, None)
        self.assertIsNot(user.email, None)

    def test_address_model_creation(self):
        address = AddressModel(
            street=fake.street_name(),
            number=fake.building_number(),
            neighborhood=fake.secondary_address(),
            city=fake.city(),
            state=fake.state(),
            patient_id=1,
        )
        self.assertIsNot(address.street, None)
        self.assertEqual(address.patient_id, 1)

    def test_patient_model_creation(self):
        patient = PatientModel(
            cellphone=fake.phone_number()[:15],
            birth_date=fake.date_time_this_century(),
            gender=GenderEnum.MALE,
            user_id=1,
        )
        self.assertIsNot(patient.cellphone, None)
        self.assertEqual(patient.user_id, 1)

    def test_doctor_model_creation(self):
        doctor = DoctorModel(
            CRM=fake.bothify(text="CRM-######"), specialty="CARDIOLOGY", user_id=1
        )
        self.assertIsNot(doctor.CRM, None)
        self.assertEqual(doctor.user_id, 1)

    def test_consultation_model_creation(self):
        consultation = ConsultationModel(
            chief_complaint=fake.text(),
            history_of_present_illness=fake.text(),
            diagnosis=fake.text(),
            treatment_plan=fake.text(),
            medical_record_id=1,
        )
        self.assertIsNot(consultation.chief_complaint, None)
        self.assertEqual(consultation.medical_record_id, 1)

    def test_diagnostic_model_creation(self):
        diagnostic = DiagnosticModel(
            description=fake.text(),
            issue_date=fake.date_time_this_year(),
            medical_record_id=1,
        )
        self.assertIsNot(diagnostic.description, None)
        self.assertEqual(diagnostic.medical_record_id, 1)

    def test_file_model_creation(self):
        file = FileModel(
            url=fake.url(),
            format=fake.file_extension(),
            hash=fake.sha256(),
            patient_uid=uuid.uuid4(),
            doctor_uid=uuid.uuid4(),
        )
        self.assertIsNot(file.url, None)

    def test_login_record_model_creation(self):
        login_record = LoginRecordModel(
            username=fake.user_name(),
            email=fake.email(),
            password_hash=fake.password(),
            role="user",
        )
        self.assertIsNot(login_record.username, None)

    def test_medical_certificated_model_creation(self):
        cert = MedicalCertificatedModel(
            purpose=fake.text(),
            period_of_leave=str(fake.random_int(min=1, max=30)),
            medical_record_id=1,
        )
        self.assertIsNot(cert.purpose, None)
        self.assertEqual(cert.medical_record_id, 1)

    def test_medical_record_model_creation(self):
        record = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=uuid.uuid4())
        self.assertIsNot(record.doctor_id, None)
        self.assertIsNot(record.patient_id, None)

    def test_prescription_item_model_creation(self):
        item = PrescriptionItemModel(
            medication_name=fake.word(), dosage=fake.word(), prescription_id=1
        )
        self.assertIsNot(item.medication_name, None)
        self.assertEqual(item.prescription_id, 1)

    def test_prescription_model_creation(self):
        prescription = PrescriptionModel(consultation_id=1)
        self.assertEqual(prescription.consultation_id, 1)
