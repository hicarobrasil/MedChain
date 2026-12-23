from unittest.mock import patch
import uuid

from app.cron.sync_blockchain import sync_medical_records_to_blockchain
from app.models.medical_record import MedicalRecordModel
from app.tests import MedChainDatabaseTestCase


class TestBlockchainSyncJob(MedChainDatabaseTestCase):

    @patch("app.cron.sync_blockchain.BlockchainService")
    def test_sync_success(self, mock_blockchain_service_class):
        """
        Test Case 1 (Sucesso): Mocke a resposta da blockchain. Insira no banco MedicalRecordModel
        com blockchain_tx_id vazio. Execute o cron. Valide se a função store_file_hash foi chamada
        com o hash correto e se o banco foi atualizado.
        """
        mock_blockchain_service = mock_blockchain_service_class.return_value
        mock_blockchain_service.store_file_hash.return_value = "tx_id_success_123"
        record = MedicalRecordModel(
            public_id=uuid.uuid4(),
            hash="hash_para_sincronizar_123",
            blockchain_tx_id=None,
            doctor_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
        )
        self.db_session.add(record)
        self.db_session.commit()
        sync_medical_records_to_blockchain(db=self.db_session)
        self.db_session.refresh(record)
        self.assertEqual(record.blockchain_tx_id, "tx_id_success_123")
        mock_blockchain_service.store_file_hash.assert_called_once_with(
            file_hash="hash_para_sincronizar_123", file_id=str(record.public_id)
        )

    @patch("app.cron.sync_blockchain.BlockchainService")
    def test_sync_no_pending_records(self, mock_blockchain_service_class):
        """
        Test Case 2 (Nenhum registro): Garanta que, se todos os registros já possuírem um
        blockchain_tx_id, o cron finalize sem disparar chamadas para a Solana.
        """
        mock_blockchain_service = mock_blockchain_service_class.return_value
        record = MedicalRecordModel(
            public_id=uuid.uuid4(),
            hash="hash_ja_sincronizado",
            blockchain_tx_id="ja_tenho_id_456",
            doctor_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
        )
        self.db_session.add(record)
        self.db_session.commit()
        sync_medical_records_to_blockchain(db=self.db_session)
        mock_blockchain_service.store_file_hash.assert_not_called()

    @patch("app.cron.sync_blockchain.BlockchainService")
    def test_sync_blockchain_resilience(self, mock_blockchain_service_class):
        """
        Test Case 3 (Resiliência/Falha na Blockchain): Simule uma falha na chamada de store_file_hash.
        Garanta que o erro seja tratado e que nenhum registro tenha o banco alterado indevidamente.
        """
        mock_blockchain_service = mock_blockchain_service_class.return_value
        mock_blockchain_service.store_file_hash.side_effect = Exception(
            "Solana Node Timeout"
        )
        public_id = uuid.uuid4()
        record = MedicalRecordModel(
            public_id=public_id,
            hash="hash_falha_teste",
            blockchain_tx_id=None,
            doctor_id=uuid.uuid4(),
            patient_id=uuid.uuid4(),
        )
        self.db_session.add(record)
        self.db_session.commit()
        sync_medical_records_to_blockchain(db=self.db_session)
        updated_record = (
            self.db_session.query(MedicalRecordModel)
            .filter_by(public_id=public_id)
            .first()
        )
        self.assertIs(updated_record.blockchain_tx_id, None)

    @patch("app.cron.sync_blockchain.BlockchainService")
    def test_skip_record_without_hash(self, service):
        record = MedicalRecordModel(doctor_id=uuid.uuid4(), patient_id=uuid.uuid4())
        self.db_session.add(record)
        self.db_session.commit()
        sync_medical_records_to_blockchain(self.db_session)
        service.return_value.store_file_hash.assert_not_called()
        self.assertIsNone(record.blockchain_tx_id)

    @patch("app.cron.sync_blockchain.SessionLocal")
    @patch("app.cron.sync_blockchain.BlockchainService")
    def test_close_owned_session_after_query_failure(self, service, session):
        session.return_value.query.side_effect = RuntimeError("indisponivel")
        with self.assertLogs("blockchain_sync_job", level="ERROR"):
            sync_medical_records_to_blockchain()
        session.return_value.close.assert_called_once_with()
        service.return_value.store_file_hash.assert_not_called()
