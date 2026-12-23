import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, mock
from uuid import UUID

import pytest

from app.blockchain.solana_client import SolanaHashStorage


class TestSolanaClient(TestCase):
    def setUp(self):
        super().setUp()
        self.path = Path(self.enterContext(TemporaryDirectory())) / "wallet.json"
        self.client = self.enterContext(
            mock.patch("app.blockchain.solana_client.Client")
        ).return_value
        self.storage = SolanaHashStorage(wallet_file=str(self.path), local=True)
        self.client.get_latest_blockhash.return_value = {
            "result": {"value": {"blockhash": "1" * 32}}
        }

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="Solathon devolve outra chave pública ao reabrir a carteira",
    )
    def test_wallet_reuse(self):
        self.assertTrue(self.path.exists())
        second = SolanaHashStorage(wallet_file=str(self.path))
        self.assertEqual(
            str(second.keypair.public_key), str(self.storage.keypair.public_key)
        )

    def test_file_identifiers(self):
        first = self.storage.generate_file_id()
        self.assertEqual(UUID(first).version, 4)
        self.assertNotEqual(first, self.storage.generate_file_id())

    def test_balance_and_airdrop(self):
        self.client.get_balance.return_value = 1500000000
        self.assertEqual(self.storage.get_balance(), 1.5)
        self.storage.airdrop(2)
        self.client.request_airdrop.assert_called_once_with(
            self.storage.keypair.public_key, 2000000000
        )
        self.client.get_balance.side_effect = ConnectionError()
        self.assertEqual(self.storage.get_balance(), 0)

    def test_blockhash_formats(self):
        for response in (
            {"result": {"blockhash": "abc"}},
            {"result": {"value": {"blockhash": "abc"}}},
            SimpleNamespace(blockhash="abc"),
            SimpleNamespace(to_string=lambda: "abc"),
        ):
            self.assertEqual(self.storage.extract_blockhash(response), "abc")
        with self.assertRaisesRegex(Exception, "extrair o blockhash"):
            self.storage.extract_blockhash({})

    def test_transaction_receipts(self):
        tx = "t" * 64
        for receipt, expected in (
            (tx, tx),
            ({"result": tx}, tx),
            (SimpleNamespace(tx_id=tx), tx),
            ({}, None),
        ):
            with self.subTest(receipt=receipt):
                self.client.send_transaction.return_value = receipt
                self.assertEqual(
                    self.storage.store_file_hash("123", "digest"), expected
                )
                transaction = self.client.send_transaction.call_args.args[0]
                self.assertEqual(
                    transaction.instructions[-1].data, b"MEDIVAULT:FILE:123:digest"
                )

    def test_transaction_unavailable(self):
        self.client.send_transaction.side_effect = ConnectionError()
        self.assertIsNone(self.storage.store_file_hash("123", "digest"))
        self.client.send_transaction.assert_called_once()

    @mock.patch("app.blockchain.solana_client.requests.post")
    def test_verify_memo(self, post):
        digest = self.storage.hash_file(b"exame")
        post.return_value.json.return_value = {
            "result": {"memo": f"MEDIVAULT:FILE:123:{digest}"}
        }
        self.assertTrue(self.storage.verify_file("123", b"exame", "tx"))
        request = json.loads(post.call_args.kwargs["data"])
        self.assertEqual(request["method"], "getTransaction")
        self.assertEqual(request["params"][0], "tx")
        self.assertFalse(self.storage.verify_file("123", b"outro", "tx"))
        post.return_value.json.return_value = {"result": None}
        self.assertFalse(self.storage.verify_file("123", b"exame", "tx"))
        post.side_effect = ConnectionError()
        self.assertFalse(self.storage.verify_file("123", b"exame", "tx"))
