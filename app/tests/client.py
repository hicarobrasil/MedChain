import asyncio
import selectors
import socket


class _PollingSelector(selectors.DefaultSelector):
    """Evita bloqueio quando o sandbox impede o aviso entre threads do asyncio."""

    def select(self, timeout=None):
        return super().select(0.01 if timeout is None else min(timeout, 0.01))


def client_loop():
    sender, receiver = socket.socketpair()
    with sender, receiver:
        try:
            sender.send(b"x")
        except PermissionError:
            return asyncio.SelectorEventLoop(_PollingSelector())
    return asyncio.new_event_loop()
