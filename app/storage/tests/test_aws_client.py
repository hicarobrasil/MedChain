from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
import os

from cryptography.fernet import Fernet
from fastapi import UploadFile

from app.storage.aws_client import S3Client


class TestAwsClient(TestCase):

    def setUp(self):
        super().setUp()
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "MEDICAL_RECORDS_API_AMAZON_S3_MEDICAL_RECORD_FILES_BUCKET_ID": "mock_bucket",
                    "MEDICAL_RECORDS_API_CRYPTO_KEY": Fernet.generate_key().decode(),
                },
            )
        )
        self.mock_boto_client = self.enterContext(patch("boto3.client")).return_value

    def test_s3client_initialization(self):
        """Garante que a classe e o bucket estao sendo lidos do .env corretamente."""
        client = S3Client()
        self.assertEqual(client.bucket_name, "mock_bucket")
        self.assertIsNot(client.fernet, None)

    def test_s3client_upload_file(self):
        """Garante o comportamento de upload pro S3."""
        client = S3Client()
        file_content = b"conteudo de teste criptografado"
        upload_file = UploadFile(filename="teste.pdf", file=BytesIO(file_content))
        key = "teste_key.pdf"
        url, file_hash = client.upload_file(upload_file, key)
        self.assertEqual(url, f"https://mock_bucket.s3.amazonaws.com/{key}")
        self.assertIsNot(file_hash, None)
        self.mock_boto_client.upload_fileobj.assert_called_once()

    def test_s3client_download_file(self):
        """Garante o comportamento de recebimento e descriptografia."""
        client = S3Client()
        original_content = b"meu conteudo secreto e sensivel"
        encrypted_content = client.fernet.encrypt(original_content)

        def mock_download_fileobj(Bucket, Key, Fileobj):
            Fileobj.write(encrypted_content)

        self.mock_boto_client.download_fileobj.side_effect = mock_download_fileobj
        downloaded_upload_file = client.download_file("teste_key.pdf")
        self.assertEqual(downloaded_upload_file.filename, "teste_key.pdf")
        self.assertEqual(downloaded_upload_file.file.read(), original_content)

    def test_missing_key(self):
        del os.environ["MEDICAL_RECORDS_API_CRYPTO_KEY"]
        with self.assertRaisesRegex(ValueError, "MEDICAL_RECORDS_API_CRYPTO_KEY"):
            S3Client()

    def test_encrypt_preserves_input_position(self):
        client = S3Client()
        source = UploadFile(filename="exame.pdf", file=BytesIO(b"exame"))
        encrypted = client.criptograph_file(source)
        self.assertEqual(source.file.read(), b"exame")
        self.assertEqual(client.fernet.decrypt(encrypted), b"exame")
