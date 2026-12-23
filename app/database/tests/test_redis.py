from unittest import TestCase
from unittest import mock

from app.database.redis import RedisClient


class TestRedis(TestCase):

    def setUp(self):
        super().setUp()
        self.connect = self.enterContext(
            mock.patch("app.database.redis.redis.from_url")
        )

    def test_fallback_and_connection_reuse(self):
        connection = mock.Mock()
        self.connect.side_effect = [ConnectionError(), connection]
        client = RedisClient("redis://redis:6379/0")
        self.assertTrue(client.add_token_to_blacklist("token", 60))
        connection.setex.assert_called_once_with("token:blacklist:token", 60, "1")
        self.assertEqual(self.connect.call_args.args[0], "redis://localhost:6379/0")
        connection.exists.side_effect = [1, 0]
        self.assertTrue(client.is_token_blacklisted("token"))
        self.assertFalse(client.is_token_blacklisted("other"))
        self.assertEqual(self.connect.call_count, 2)
        client.close()
        connection.close.assert_called_once_with()

    def test_clear_only_blacklisted_tokens(self):
        connection = self.connect.return_value
        connection.keys.side_effect = [[], ["token:blacklist:a", "token:blacklist:b"]]
        client = RedisClient()
        self.assertTrue(client.clear_blacklist())
        connection.delete.assert_not_called()
        self.assertTrue(client.clear_blacklist())
        connection.keys.assert_called_with("token:blacklist:*")
        connection.delete.assert_called_once_with(
            "token:blacklist:a", "token:blacklist:b"
        )

    def test_unavailable(self):
        self.check_failure(True)

    def test_command_failure(self):
        self.check_failure(False)

    def check_failure(self, unavailable):
        connect = self.connect
        if unavailable:
            connect.side_effect = ConnectionError()
        else:
            connection = connect.return_value
            connection.setex.side_effect = ConnectionError()
            connection.exists.side_effect = ConnectionError()
            connection.keys.side_effect = ConnectionError()
        client = RedisClient()
        self.assertFalse(client.add_token_to_blacklist("token", 60))
        self.assertFalse(client.is_token_blacklisted("token"))
        self.assertFalse(client.clear_blacklist())
