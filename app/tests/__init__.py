from unittest import TestCase, mock
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import AuthenticatedUser, UserRole, get_user
from app.database import Base, get_db
from app.dependencies import admin_only, user_or_admin
from app.tests.client import client_loop

with mock.patch("app.database.init_db"):
    from app.main import app


class MedChainDatabaseTestCase(TestCase):
    def setUp(self):
        super().setUp()
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.db_session = self.enterContext(Session(engine, autoflush=False))


class MedChainAPITestCase(MedChainDatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(
            mock.patch.dict(app.dependency_overrides, {get_db: lambda: self.db_session})
        )
        self.test_client = self.enterContext(
            TestClient(app, backend_options={"loop_factory": client_loop})
        )

    @staticmethod
    def mock_authenticated_admin():
        return mock.MagicMock(
            spec=AuthenticatedUser,
            role=UserRole.ADMIN,
            email="admin@test.com",
            public_id=UUID("550e8400-e29b-41d4-a716-446655440000"),
            is_authenticated=True,
        )


class AdminAPITestCase(MedChainAPITestCase):
    def setUp(self):
        super().setUp()
        app.dependency_overrides.update(
            {
                get_user: self.mock_authenticated_admin,
                admin_only: lambda: True,
                user_or_admin: lambda: True,
            }
        )
