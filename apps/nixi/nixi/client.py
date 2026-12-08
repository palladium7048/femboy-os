"""One interface for talking to Nixi, with or without the daemon."""
import json
import socket

from . import config
from .agent import Agent


class Local:
    """Runs the agent inside the calling process (no daemon needed)."""
    kind = "local"

    def __init__(self, agent=None):
        self.agent = agent or Agent(config.load())

    def turn(self, text, confirm):
        yield from self.agent.turn(text, confirm)

    def set_mode(self, mode):
        self.agent.set_mode(mode)


class Remote:
    kind = "daemon"

    def __init__(self, path=None, session="main"):
        self.path = str(path or config.socket_path())
        self.session = session
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(5)
        try:
            self.sock.connect(self.path)
        except OSError:
            self.sock.close()
            raise
        self.sock.settimeout(None)
        self.file = self.sock.makefile("rwb", buffering=0)

    def _send(self, message):
        self.file.write((json.dumps(message, ensure_ascii=False) + "\n").encode())

    def turn(self, text, confirm):
        from .broker import Request
        self._send({"op": "chat", "text": text, "session": self.session})
        while line := self.file.readline():
            event = json.loads(line)
            if event["type"] == "confirm":
                request = Request(**event["request"])
                try:
                    allow = bool(confirm(request))
                except Exception:
                    allow = False
                self._send({"op": "confirm", "id": request.id, "allow": allow})
                continue
            yield event
            if event["type"] == "done":
                return
        yield {"type": "error", "message": "Соединение с Nixi прервано."}
        yield {"type": "done"}

    def set_mode(self, mode):
        self._send({"op": "set_mode", "mode": mode})
        self.file.readline()

    def close(self):
        try:
            self.file.close()
        finally:
            self.sock.close()


def connect():
    """Prefer the daemon so history is shared; fall back to in-process."""
    try:
        return Remote()
    except OSError:
        return Local()
