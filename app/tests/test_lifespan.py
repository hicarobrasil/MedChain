import asyncio
import os
from unittest import IsolatedAsyncioTestCase, mock

from app.main import app, lifespan, sync_medical_records_to_blockchain


class TestLifespan(IsolatedAsyncioTestCase):
    async def test_worker_stops_on_shutdown(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("DISABLE_BACKGROUND_TASKS", None)
            started = asyncio.Event()

            async def sync(job):
                started.set()
                raise RuntimeError("offline")

            with mock.patch(
                "app.main.asyncio.to_thread", side_effect=sync
            ) as run, self.assertLogs(level="ERROR"):
                async with lifespan(app):
                    await asyncio.wait_for(started.wait(), timeout=1)
                run.assert_awaited_once_with(sync_medical_records_to_blockchain)
