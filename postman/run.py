"""Execute com python -m postman.run na raiz do projeto."""
import asyncio
from pathlib import Path
import shutil
import socket

import uvicorn


async def main():
    newman = shutil.which("newman")
    if not newman:
        raise SystemExit("Instale o Newman com npm install -g newman@6")

    from postman.server import app

    collection = Path(__file__).with_name("MedChain.postman_collection.json")
    server = uvicorn.Server(uvicorn.Config(app, access_log=False))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        task = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            while not server.started:
                if task.done():
                    await task
                    raise SystemExit("A API de teste não iniciou.")
                await asyncio.sleep(0.05)
            process = await asyncio.create_subprocess_exec(
                newman, "run", str(collection), "--env-var", f"baseUrl={url}", "--bail"
            )
            return await process.wait()
        finally:
            server.should_exit = True
            await task


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
