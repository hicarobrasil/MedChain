from datetime import date, datetime, timezone
import os

from cryptography.fernet import Fernet

from app.models.doctor import DoctorModel, SpecialtyEnum
from app.models.file import FileModel
from app.models.patient import GenderEnum, PatientModel
from app.models.user import StatusEnum, UserModel

CONTEUDO = b"conteudo-do-exame"


def create_file(db_session, tmp_path):
    doctor_user = UserModel(
        full_name="Doctor",
        email="doc.file@test.com",
        password="hash",
        status=StatusEnum.ACTIVE,
    )
    patient_user = UserModel(
        full_name="Patient",
        email="pat.file@test.com",
        password="hash",
        status=StatusEnum.ACTIVE,
    )
    db_session.add_all([doctor_user, patient_user])
    db_session.commit()
    doctor = DoctorModel(
        user_id=doctor_user.id, CRM="999", specialty=SpecialtyEnum.GENERAL
    )
    patient = PatientModel(
        cellphone="123",
        birth_date=date(1990, 1, 1),
        gender=GenderEnum.MALE,
        user_id=patient_user.id,
    )
    db_session.add_all([doctor, patient])
    db_session.commit()
    caminho = tmp_path / "exame.bin"
    chave = os.environ["MEDICAL_RECORDS_API_CRYPTO_KEY"]
    caminho.write_bytes(Fernet(chave.encode()).encrypt(CONTEUDO))
    arquivo = FileModel(
        url=str(caminho),
        format="application/pdf",
        description="Exame",
        hash="hash-do-exame",
        created_date=datetime.now(timezone.utc),
        patient_uid=patient.public_id,
        doctor_uid=doctor.public_id,
    )
    db_session.add(arquivo)
    db_session.commit()
    db_session.refresh(arquivo)
    return (arquivo, patient)
