from unittest import mock

from sqlalchemy.exc import IntegrityError

from app.auth.tests.factories import create_user
from app.auth.utils import create_access_token, decode_token
from app.medical_record.tests.factories import create_doctor_and_patient
from app.models.address import AddressModel
from app.models.doctor import DoctorModel
from app.models.login_record import User
from app.tests import MedChainAPITestCase


class TestProfiles(MedChainAPITestCase):
    def setUp(self):
        super().setUp()
        self.url = "/api/v1/auth/"
        self.data = dict(
            email="doctor@example.org",
            password="password123",
            full_name="Ana Lima",
            CRM="456",
            specialty="GENERAL",
        )
        self.enterContext(
            mock.patch(
                "app.auth.dependencies.get_session",
                side_effect=lambda: iter([self.db_session]),
            )
        )
        self.enterContext(
            mock.patch(
                "app.auth.dependencies.redis_client.is_token_blacklisted",
                return_value=False,
            )
        )

    def authenticate(self, user):
        user.is_verified = True
        self.db_session.commit()
        token = create_access_token(
            {"email": user.email, "user_uid": str(user.uid), "role": user.role}
        )
        self.test_client.headers["Authorization"] = f"Bearer {token}"

    def login(self, email):
        response = self.test_client.post(
            self.url + "login", json={"email": email, "password": "password123"}
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["user"]

    def test_register_and_login_doctor(self):
        response = self.test_client.post(self.url + "register-doctor", json=self.data)
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(decode_token(body["refresh_token"])["refresh"])
        self.assertEqual(decode_token(body["access_token"])["user"]["role"], "doctor")
        user = self.db_session.query(User).one()
        self.assertTrue(user.is_verified)
        self.assertEqual(user.role, "doctor")
        self.assertEqual(self.login(user.email)["public_id"], body["user"]["public_id"])
        self.test_client.headers["Authorization"] = "Bearer " + body["access_token"]
        profile = self.test_client.get(self.url + "me")
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()["CRM"], self.data["CRM"])
        self.assertEqual(profile.json()["full_name"], self.data["full_name"])

    def test_existing_login(self):
        user = create_user(self.db_session, self.data["email"])
        self.assertEqual(
            self.test_client.post(
                self.url + "register-doctor", json=self.data
            ).status_code,
            409,
        )
        self.assertEqual(self.db_session.query(DoctorModel).count(), 0)
        self.assertEqual(user.role, "patient")

    def test_registration_conflicts_roll_back(self):
        for constraint in ("doctor_CRM_key", "email"):
            with self.subTest(constraint=constraint), mock.patch.object(
                self.db_session,
                "commit",
                side_effect=IntegrityError("", {}, Exception(constraint)),
            ):
                response = self.test_client.post(
                    self.url + "register-doctor", json=self.data
                )
                self.assertEqual(response.status_code, 409)
                self.assertEqual(self.db_session.query(User).count(), 0)

    def test_complete_registration(self):
        url = self.url + "complete-doctor"
        self.assertEqual(self.test_client.post(url, json=self.data).status_code, 404)
        user = create_user(self.db_session, self.data["email"])
        self.assertEqual(
            self.test_client.post(
                url, json={**self.data, "password": "wrong123"}
            ).status_code,
            401,
        )
        self.assertEqual(self.db_session.query(DoctorModel).count(), 0)
        response = self.test_client.post(
            url, json={**self.data, "specialty": "unknown"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(user.role, "doctor")
        self.assertEqual(
            self.db_session.query(DoctorModel).one().specialty.value, "OTHER"
        )
        self.assertEqual(self.test_client.post(url, json=self.data).status_code, 400)

    def test_patient_profile(self):
        _, patient = create_doctor_and_patient(self.db_session)
        self.db_session.add(
            AddressModel(
                patient_id=patient.id,
                street="Rua A",
                number="123",
                city="Recife",
                state="PE",
                neighborhood="Centro",
            )
        )
        user = create_user(self.db_session, patient.user.email)
        self.authenticate(user)
        profile = self.test_client.get(self.url + "me")
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()["patient_public_id"], str(patient.public_id))
        self.assertEqual(profile.json()["address"]["city"], "Recife")
        login = self.login(user.email)
        self.assertEqual(login["address"], profile.json()["address"])
        self.assertEqual(login["patient_public_id"], str(patient.public_id))

    def test_check_role_permissions(self):
        user = create_user(self.db_session)
        self.authenticate(user)
        url = self.url + "check-role"
        own = self.test_client.get(url, params={"email": user.email.upper()})
        self.assertEqual(own.status_code, 200)
        self.assertEqual(own.json()["resolved_role"], "patient")
        self.assertEqual(
            self.test_client.get(
                url, params={"email": "other@example.org"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.test_client.get(self.url + "fix-doctor-roles").status_code, 403
        )

    def test_admin_reconciles_roles_once(self):
        doctor, _ = create_doctor_and_patient(self.db_session)
        user = create_user(self.db_session, doctor.user.email)
        user.role = "user"
        admin = create_user(self.db_session, "admin@example.org")
        admin.role = "admin"
        self.authenticate(admin)
        response = self.test_client.get(
            self.url + "check-role", params={"email": user.email}
        )
        self.assertEqual(response.json()["resolved_role"], "doctor")
        verify = self.url + "verify-account/"
        self.assertEqual(
            self.test_client.post(verify + "unknown@example.org").status_code, 404
        )
        for _ in range(2):
            self.assertEqual(
                self.test_client.post(verify + user.email).status_code, 200
            )
        self.assertTrue(user.is_verified)
        url = self.url + "fix-doctor-roles"
        self.assertEqual(self.test_client.get(url).json()["updated"], [user.email])
        self.assertEqual(user.role, "doctor")
        self.assertEqual(self.test_client.get(url).json()["count"], 0)
