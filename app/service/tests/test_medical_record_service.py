from unittest.mock import patch
import uuid

from app.blockchain.solana_client import SolanaHashStorage
from app.models.medical_record import MedicalRecordModel
from app.service.medical_record_service import MedicalRecordService
from app.tests import MedChainDatabaseTestCase


class TestMedicalRecordService(MedChainDatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(SolanaHashStorage, "_load_or_create_keypair"))
        self.enterContext(patch("app.service.medical_record_service.S3Client"))

    def test_find_by_id(self):
        record = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=uuid.uuid4())
        self.db_session.add(record)
        self.db_session.commit()
        service = MedicalRecordService(self.db_session)
        self.assertIs(service.get_medical_record(record.id), record)
        self.assertIsNone(service.get_medical_record(record.id + 1))

    @patch.object(SolanaHashStorage, "store_file_hash")
    @patch.object(SolanaHashStorage, "hash_file")
    def test_create_medical_record(self, mock_hash_file, mock_store_hash):
        mock_hash_file.return_value = "mocked_file_hash_123"
        mock_store_hash.return_value = "mocked_tx_id_456"
        doctor_id = uuid.uuid4()
        patient_id = uuid.uuid4()
        data = {"patient_id": patient_id, "doctor_id": doctor_id}
        service = MedicalRecordService(self.db_session)
        record = service.create_medical_record(data)
        self.assertIsNot(record, None)
        self.assertEqual(record.patient_id, patient_id)
        self.assertEqual(record.doctor_id, doctor_id)
        self.assertEqual(record.blockchain_tx_id, "mocked_tx_id_456")
        mock_hash_file.assert_called_once()
        mock_store_hash.assert_called_once()

    @patch.object(SolanaHashStorage, "store_file_hash")
    @patch.object(SolanaHashStorage, "hash_file")
    def test_create_medical_record_exception_handling(
        self, mock_hash_file, mock_store_hash
    ):
        mock_hash_file.return_value = "mocked_file_hash_123"
        mock_store_hash.side_effect = Exception("Blockchain failure")
        doctor_id = uuid.uuid4()
        patient_id = uuid.uuid4()
        data = {"patient_id": patient_id, "doctor_id": doctor_id}
        service = MedicalRecordService(self.db_session)
        record = service.create_medical_record(data)
        self.assertIs(record.blockchain_tx_id, None)
        mock_store_hash.assert_called_once()

    def test_get_medical_records_by_patient(self):
        patient_id = uuid.uuid4()
        record1 = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=patient_id)
        record2 = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=uuid.uuid4())
        self.db_session.add_all([record1, record2])
        self.db_session.commit()
        service = MedicalRecordService(self.db_session)
        records = service.get_medical_records_by_patient(patient_id)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].patient_id, patient_id)

    def test_get_medical_records_by_doctor(self):
        doctor_id = uuid.uuid4()
        record1 = MedicalRecordModel(doctor_id=doctor_id, patient_id=uuid.uuid4())
        record2 = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=uuid.uuid4())
        self.db_session.add_all([record1, record2])
        self.db_session.commit()
        service = MedicalRecordService(self.db_session)
        records = service.get_medical_records_by_doctor(doctor_id)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].doctor_id, doctor_id)

    def test_get_all_medical_records(self):
        record1 = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=uuid.uuid4())
        record2 = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=uuid.uuid4())
        self.db_session.add_all([record1, record2])
        self.db_session.commit()
        service = MedicalRecordService(self.db_session)
        records = service.get_all_medical_records(skip=0, limit=1)
        self.assertEqual(len(records), 1)
