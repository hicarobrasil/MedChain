from unittest import TestCase, mock

from sqlalchemy import create_engine, inspect, text

from app import database


class TestSession(TestCase):
    def setUp(self):
        super().setUp()
        self.session = self.enterContext(
            mock.patch.object(database, "Session")
        ).return_value

    def test_normal_close(self):
        sessions = database.get_session()
        self.assertIs(next(sessions), self.session)
        sessions.close()
        self.session.close.assert_called_once()
        self.session.rollback.assert_not_called()

    def test_exception_rolls_back_before_close(self):
        sessions = database.get_session()
        next(sessions)
        with self.assertRaisesRegex(ValueError, "invalido"):
            sessions.throw(ValueError("invalido"))
        self.assertEqual(
            self.session.method_calls, [mock.call.rollback(), mock.call.close()]
        )

    def test_add_missing_transaction_column_once(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with engine.begin() as conn:
            conn.execute(text("CREATE TABLE files (id INTEGER PRIMARY KEY)"))
            conn.execute(text("INSERT INTO files VALUES (7)"))
        with mock.patch.object(database, "engine", engine):
            database.init_db()
            database.init_db()
        columns = inspect(engine).get_columns("files")
        self.assertIn("blockchain_tx_id", [col["name"] for col in columns])
        with engine.connect() as conn:
            self.assertEqual(
                tuple(
                    conn.execute(text("SELECT id, blockchain_tx_id FROM files")).one()
                ),
                (7, None),
            )
