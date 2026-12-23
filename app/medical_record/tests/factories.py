from datetime import date
from types import SimpleNamespace
from uuid import uuid4


from app.models.doctor import DoctorModel, SpecialtyEnum
from app.models.patient import PatientModel, GenderEnum
from app.models.user import UserModel, StatusEnum


def build_record():
    user = SimpleNamespace(
        public_id=uuid4(), full_name="Ana", email="ana@example.org", status="active"
    )
    patient = SimpleNamespace(
        public_id=uuid4(),
        cellphone="123",
        birth_date=date(1990, 1, 1),
        gender="F",
        user=user,
    )
    doctor = SimpleNamespace(
        public_id=uuid4(), CRM="123", specialty="general", user=None
    )
    return SimpleNamespace(
        id=1,
        public_id=uuid4(),
        patient=patient,
        doctor=doctor,
        patient_id=patient.public_id,
        doctor_id=doctor.public_id,
        created_date=date(2025, 1, 1),
        updated_date=None,
        hash="abc",
        blockchain_tx_id=None,
    )


def create_doctor_and_patient(session):
    doctor_user = UserModel(
        full_name="Doctor",
        email="doc@test.com",
        password="hash",
        status=StatusEnum.ACTIVE,
    )
    session.add(doctor_user)
    session.commit()
    doctor = DoctorModel(
        user_id=doctor_user.id, CRM="123", specialty=SpecialtyEnum.GENERAL
    )
    session.add(doctor)
    session.commit()
    patient_user = UserModel(
        full_name="Patient",
        email="pat@test.com",
        password="hash",
        status=StatusEnum.ACTIVE,
    )
    session.add(patient_user)
    session.commit()
    patient = PatientModel(
        cellphone="123",
        birth_date=date(1990, 1, 1),
        gender=GenderEnum.MALE,
        user_id=patient_user.id,
    )
    session.add(patient)
    session.commit()
    return doctor, patient
