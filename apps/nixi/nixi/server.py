"""femboy-agentd: a per-user daemon on a private Unix socket (JSON lines).

Client -> server: {"op": "chat", "text": str, "session": str}
                  {"op": "confirm", "id": str, "allow": bool}
                  {"op": "set_mode", "mode": "ask"|"auto"}
                  {"op": "reset"} | {"op": "status"}
Server -> client: agent events plus {"type": "confirm", "request": {...}}.
"""
import asyncio
import dataclasses
import json
import os
import socket
import stat
import struct
import threading

from . import config
from .agent import Agent

CONFIRM_TIMEOUT = 300


class Daemon:
    def __init__(self, path=None, agent_factory=None):
        self.path = path or config.socket_path()
        self.agent_factory = agent_factory or (lambda: Agent(config.load()))
        self.sessions = {}
        self.lock = threading.Lock()

    def agent(self, name):
        with self.lock:
            if name not in self.sessions:
                self.sessions[name] = self.agent_factory()
            return self.sessions[name]

    async def start(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            if not stat.S_ISSOCK(self.path.stat().st_mode):
                raise RuntimeError(f"Refusing to replace non-socket path: {self.path}")
            self.path.unlink()
        server = await asyncio.start_unix_server(self.handle, path=str(self.path))
        os.chmod(self.path, 0o600)
        return server

    @staticmethod
    def _same_user(writer):
        sock = writer.get_extra_info("socket")
        try:
            creds = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
        except OSError:
            return False
        _, uid, _ = struct.unpack("3i", creds)
        return uid == os.getuid()

    async def handle(self, reader, writer):
        if not self._same_user(writer):
            writer.close()
            return
        loop = asyncio.get_running_loop()
        out = asyncio.Queue()
        pending = {}  # confirmation id -> (threading.Event, [answer])
        pending_lock = threading.Lock()

        async def pump():
            while True:
                item = await out.get()
                if item is None:
                    return
                writer.write((json.dumps(item, ensure_ascii=False) + "\n").encode())
                await writer.drain()

        pump_task = asyncio.create_task(pump())

        def emit(event):
            loop.call_soon_threadsafe(out.put_nowait, event)

        def confirm(request):
            gate = threading.Event()
            answer = [False]
            with pending_lock:
                pending[request.id] = (gate, answer)
            emit({"type": "confirm", "request": dataclasses.asdict(request)})
            gate.wait(CONFIRM_TIMEOUT)
            with pending_lock:
                pending.pop(request.id, None)
            return answer[0]

        def run_turn(agent, text):
            try:
                for event in agent.turn(text, confirm):
                    emit(event)
            except Exception as error:  # never let a thread die silently
                emit({"type": "error", "message": f"Internal error: {error}"})
                emit({"type": "done"})

        try:
            while line := await reader.readline():
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    emit({"type": "error", "message": "Bad JSON"})
                    continue
                if not isinstance(message, dict):
                    emit({"type": "error", "message": "Message must be a JSON object"})
                    continue
                op = message.get("op")
                if op == "chat":
                    try:
                        agent = await loop.run_in_executor(None, self.agent, message.get("session", "main"))
                    except Exception as error:
                        emit({"type": "error", "message": str(error)})
                        emit({"type": "done"})
                        continue
                    threading.Thread(target=run_turn, args=(agent, str(message.get("text", ""))), daemon=True).start()
                elif op == "confirm":
                    with pending_lock:
                        entry = pending.get(message.get("id"))
                    if entry:
                        entry[1][0] = bool(message.get("allow"))
                        entry[0].set()
                elif op == "set_mode" and message.get("mode") in config.MODES:
                    for agent in self.sessions.values():
                        agent.set_mode(message["mode"])
                    emit({"type": "status", "mode": message["mode"]})
                elif op == "reset":
                    self.sessions.clear()
                    emit({"type": "status", "state": "reset"})
                elif op == "status":
                    emit({"type": "status", "sessions": len(self.sessions)})
        finally:
            with pending_lock:
                gates = list(pending.values())
            for gate, _ in gates:
                gate.set()  # unanswered requests are denied, never approved
            await out.put(None)
            await pump_task
            writer.close()
            await writer.wait_closed()


def main():
    daemon = Daemon()

    async def run():
        server = await daemon.start()
        async with server:
            await server.serve_forever()

    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
    finally:
        daemon.path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
