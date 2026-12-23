from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import mock
from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from app.auth import UserRole, get_user
from app.file.tests import factories
from app.main import app
from app.tests import MedChainAPITestCase


class TestFileAccess(MedChainAPITestCase):
    def setUp(self):
        super().setUp()
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(directory))
        self.file, self.patient = factories.create_file(
            self.db_session, Path(directory)
        )
        self.user = SimpleNamespace(role=UserRole.DOCTOR, email="doc.file@test.com")
        app.dependency_overrides[get_user] = lambda: self.user
        self.url = f"/api/v1/files/{self.file.id}/"
        self.storage = self.enterContext(
            mock.patch("app.file.views.SolanaHashStorage")
        ).return_value
        self.storage.hash_file.return_value = "new-hash"
        self.storage.store_file_hash.return_value = "tx-1"

    def upload(self, content=b"novo exame", mime="application/pdf", patient=None):
        return self.test_client.post(
            "/api/v1/files/upload/",
            data={"patient_uid": str(patient or self.patient.public_id)},
            files={"file": ("resultado.pdf", content, mime)},
        )

    def test_linked_doctor(self):
        """O médico vinculado pode consultar o arquivo e a lista do paciente."""
        result = self.test_client.get(self.url)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["id"], self.file.id)
        result = self.test_client.get(
            f"/api/v1/files/by-patient/{self.patient.public_id}/"
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual([item["id"] for item in result.json()], [self.file.id])

    def test_patient_access(self):
        self.user.role = UserRole.PATIENT
        self.user.email = "pat.file@test.com"
        self.assertEqual(self.test_client.get(self.url).status_code, 200)
        self.assertEqual(
            self.test_client.get(f"/api/v1/files/by-patient/{uuid4()}/").status_code,
            403,
        )
        self.assertEqual(self.upload().status_code, 403)

    def test_unrelated_user(self):
        self.user.email = "other@example.org"
        for role in (UserRole.DOCTOR, UserRole.PATIENT):
            with self.subTest(role=role):
                self.user.role = role
                self.assertEqual(self.test_client.get(self.url).status_code, 403)
                self.assertEqual(
                    self.test_client.get(self.url + "content/").status_code, 403
                )

    def test_missing_file(self):
        for suffix in ("", "content/"):
            self.assertEqual(
                self.test_client.get(f"/api/v1/files/999/{suffix}").status_code, 404
            )
        Path(self.file.url).unlink()
        self.assertEqual(self.test_client.get(self.url + "content/").status_code, 404)

    def test_invalid_content(self):
        Path(self.file.url).write_bytes(b"invalid")
        self.assertEqual(self.test_client.get(self.url + "content/").status_code, 500)

    def test_upload_and_download(self):
        """Confere o conteúdo salvo no disco e o retorno pelo download."""
        result = self.upload()
        self.assertEqual(result.status_code, 201)
        file_id = result.json()["id"]
        self.storage.store_file_hash.assert_called_once_with(str(file_id), "new-hash")
        (stored,) = Path("uploads").glob("*.pdf")
        self.assertNotIn(b"novo exame", stored.read_bytes())
        download = self.test_client.get(f"/api/v1/files/{file_id}/content/")
        self.assertEqual(download.content, b"novo exame")
        self.assertEqual(download.headers["cache-control"], "private, no-store")

    def test_invalid_upload(self):
        self.assertEqual(self.upload(content=b"").status_code, 400)
        self.assertEqual(self.upload(mime="text/plain").status_code, 400)
        self.assertEqual(self.upload(patient=uuid4()).status_code, 404)
        self.storage.hash_file.assert_not_called()

    def test_duplicate_file(self):
        self.storage.hash_file.return_value = self.file.hash
        self.assertEqual(self.upload().status_code, 409)
        self.storage.store_file_hash.assert_not_called()

    def test_conflict_removes_orphan_file(self):
        with mock.patch.object(
            self.db_session, "commit", side_effect=IntegrityError("", {}, Exception())
        ):
            self.assertEqual(self.upload().status_code, 409)
        self.assertEqual(list(Path("uploads").iterdir()), [])
        self.storage.store_file_hash.assert_not_called()

    def test_blockchain_unavailable(self):
        self.storage.store_file_hash.side_effect = ConnectionError()
        result = self.upload()
        self.assertEqual(result.status_code, 201)
        file_id = result.json()["id"]
        self.assertEqual(
            self.test_client.get(f"/api/v1/files/{file_id}/content/").content,
            b"novo exame",
        )

    def test_missing_content_keeps_metadata(self):
        Path(self.file.url).unlink()
        response = self.test_client.get(
            f"/api/v1/files/patient/{self.patient.public_id}/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["id"], self.file.id)
        self.assertIsNone(response.json()[0]["content"])

    def test_content_listing_scope(self):
        url = "/api/v1/files/patient/"
        self.assertEqual(
            self.test_client.get(url + str(uuid4()) + "/").status_code, 404
        )
        self.user.role = UserRole.PATIENT
        self.user.email = self.patient.user.email
        self.assertEqual(
            self.test_client.get(url + str(uuid4()) + "/").status_code, 403
        )
        self.assertEqual(
            self.test_client.get(url + str(self.patient.public_id) + "/").status_code,
            200,
        )

    def test_unknown_uploader(self):
        self.user.email = "missing@example.org"
        self.assertEqual(self.upload().status_code, 401)
        self.user.email = self.patient.user.email
        self.assertEqual(self.upload().status_code, 403)
        self.storage.hash_file.assert_not_called()

    def test_unlinked_patient(self):
        self.db_session.delete(self.file)
        self.db_session.commit()
        self.assertEqual(self.upload().status_code, 403)
        self.storage.hash_file.assert_not_called()

    def test_storage_failure(self):
        self.storage.hash_file.side_effect = RuntimeError("offline")
        self.assertEqual(self.upload().status_code, 500)
        self.assertFalse(Path("uploads").exists())

    def test_unreadable_file(self):
        with mock.patch("app.file.views.open", side_effect=PermissionError()):
            response = self.test_client.get(self.url + "content/")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(self.file.url, response.text)
