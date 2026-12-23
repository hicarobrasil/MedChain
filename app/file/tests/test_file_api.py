from pathlib import Path
from tempfile import TemporaryDirectory
import base64

from fastapi import status

from app.file.tests import factories
from app.tests import AdminAPITestCase


class TestFileApi(AdminAPITestCase):

    def setUp(self):
        super().setUp()
        self.tmp_path = Path(self.enterContext(TemporaryDirectory()))

    def test_list_by_patient(self):
        arquivo, patient = factories.create_file(self.db_session, self.tmp_path)
        response = self.test_client.get(
            f"/api/v1/files/by-patient/{patient.public_id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        corpo = response.json()
        self.assertEqual(len(corpo), 1)
        self.assertEqual(corpo[0]["id"], arquivo.id)
        self.assertEqual(corpo[0]["description"], "Exame")

    def test_get_all_files_by_patient_traz_conteudo_decriptado(self):
        arquivo, patient = factories.create_file(self.db_session, self.tmp_path)
        response = self.test_client.get(f"/api/v1/files/patient/{patient.public_id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        corpo = response.json()
        self.assertEqual(len(corpo), 1)
        self.assertEqual(corpo[0]["id"], arquivo.id)
        self.assertEqual(base64.b64decode(corpo[0]["content"]), factories.CONTEUDO)

    def test_download_file_retorna_conteudo_decriptado(self):
        arquivo, _ = factories.create_file(self.db_session, self.tmp_path)
        response = self.test_client.get(f"/api/v1/files/{arquivo.id}/content/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.content, factories.CONTEUDO)
