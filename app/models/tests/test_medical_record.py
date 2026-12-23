import uuid

from sqlalchemy.exc import IntegrityError

from app.models.medical_record import MedicalRecordModel
from app.tests import MedChainDatabaseTestCase


class TestMedicalRecordModel(MedChainDatabaseTestCase):

    def test_medical_record_default_values(self):
        """
        Test Case 1 (Campos do Model): Valide as restrições do MedicalRecordModel,
        garantindo que o campo blockchain_tx_id aceite valores nulos/vazios por padrão.
        """
        record = MedicalRecordModel(
            public_id=uuid.uuid4(),
            doctor_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hash="some_hash_123",
        )
        self.db_session.add(record)
        self.db_session.commit()
        self.assertIs(record.blockchain_tx_id, None)
        self.assertTrue(isinstance(record.id, int))
        self.assertTrue(isinstance(record.public_id, uuid.UUID))

    def test_medical_record_update_blockchain_id(self):
        """
        Valida que o campo blockchain_tx_id armazena strings corretamente após a atualização.
        """
        record = MedicalRecordModel(
            public_id=uuid.uuid4(),
            doctor_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hash="some_hash_456",
        )
        self.db_session.add(record)
        self.db_session.commit()
        tx_id = "5H6p..."
        record.blockchain_tx_id = tx_id
        self.db_session.commit()
        self.db_session.refresh(record)
        self.assertEqual(record.blockchain_tx_id, tx_id)

    def test_medical_record_hash_uniqueness(self):
        """
        Valida que o campo hash é único (conforme definido no model).
        """
        common_hash = "unique_hash_789"
        record1 = MedicalRecordModel(
            public_id=uuid.uuid4(),
            doctor_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hash=common_hash,
        )
        self.db_session.add(record1)
        self.db_session.commit()
        record2 = MedicalRecordModel(
            public_id=uuid.uuid4(),
            doctor_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
            hash=common_hash,
        )
        self.db_session.add(record2)
        with self.assertRaises(IntegrityError):
            self.db_session.commit()
