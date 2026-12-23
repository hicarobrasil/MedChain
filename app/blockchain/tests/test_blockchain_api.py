from unittest.mock import patch

from app.tests import MedChainAPITestCase


class TestBlockchainAPI(MedChainAPITestCase):

    @patch("app.blockchain.routes.BlockchainService")
    def test_store_hash_success(self, mock_service_class):
        """
        Test Case 1 (Payload Válido): Envie um hash válido via POST.
        Verifique o status code 201 e a estrutura do JSON de retorno.
        """
        mock_service = mock_service_class.return_value
        mock_service.store_file_hash.return_value = "fake_tx_id_view_123"
        payload = {"file_hash": "valid_sha256_hash_here", "file_id": "test_file_001"}
        response = self.test_client.post("/api/v1/blockchain/store-hash", json=payload)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["blockchain_tx_id"], "fake_tx_id_view_123")
        self.assertIn("success", data["message"].lower())

    def test_store_hash_invalid_payload(self):
        """
        Test Case 2 (Payload Inválido/Missing): Envie requisições sem o parâmetro do hash.
        Garanta o retorno de erro 422 (Unprocessable Entity - padrão FastAPI para validação).
        """
        payload = {"file_id": "test_file_001"}
        response = self.test_client.post("/api/v1/blockchain/store-hash", json=payload)
        self.assertEqual(response.status_code, 422)
        self.assertIn("detail", response.json())

    @patch("app.blockchain.routes.BlockchainService")
    def test_store_hash_service_error(self, mock_service_class):
        """
        Testa o tratamento de erro quando o serviço falha.
        """
        mock_service = mock_service_class.return_value
        mock_service.store_file_hash.side_effect = Exception(
            "Solana transaction failed"
        )
        payload = {"file_hash": "valid_hash"}
        response = self.test_client.post("/api/v1/blockchain/store-hash", json=payload)
        self.assertEqual(response.status_code, 500)
        self.assertIn("Error storing hash", response.json()["detail"])
