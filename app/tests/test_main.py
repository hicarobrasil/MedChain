from app.main import app
from app.tests import MedChainAPITestCase


class TestMain(MedChainAPITestCase):

    def test_app_creation(self):
        self.assertEqual(app.title, "MediVault API")

    def test_doctor_route(self):
        self.assertEqual(app.url_path_for("create_doctor"), "/api/v1/doctors/")
