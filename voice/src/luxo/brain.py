"""Conversation with an Ollama model, using the session interface causette expects."""

import http.client
import json
import logging
import subprocess
import threading
import time

from causette import procs

log = logging.getLogger(__name__)
_TUNNEL_PORT = 11435
_CONTEXT = 8192  # must be the same when loading and chatting, or Ollama reloads the model
_KEPT_TURNS = 24  # messages kept in memory, not counting the prompt


class Tunnel:
    """Ollama only listens on its own machine: go through ssh rather than open it to the network."""

    def __init__(self, host: str):
        self.host = host
        self.port = _TUNNEL_PORT if host else 11434
        self.proc: subprocess.Popen | None = None
        self.lock = threading.Lock()

    def ensure(self) -> None:
        if not self.host:
            return
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                # ControlPath=none: otherwise the tunnel joins a shared connection and outlives it.
                self.proc = procs.spawn(
                    ["ssh", "-N", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "ControlPath=none",
                     "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
                     "-L", f"127.0.0.1:{self.port}:127.0.0.1:11434", self.host],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    break
                try:
                    c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
                    c.request("GET", "/api/version")
                    c.getresponse().read()
                    c.close()
                    return
                except (OSError, http.client.HTTPException):
                    time.sleep(0.1)
            procs.stop(self.proc, timeout=0.3)
            self.proc = None
            raise ConnectionError(f"{self.host} does not answer: the machine is off, or Ollama is stopped")

    def stop(self) -> None:
        procs.stop(self.proc, timeout=0.5)
        self.proc = None


class OllamaSession:
    def __init__(self, tunnel: Tunnel, model: str, prompt: str, on_delta, on_done, on_error):
        self.tunnel, self.model, self.prompt = tunnel, model, prompt
        self.on_delta, self.on_done, self.on_error = on_delta, on_done, on_error
        self.messages: list[dict] = []
        self.turn = 0  # changing this number drops the reply in progress
        self.lock = threading.Lock()
        self.connection: http.client.HTTPConnection | None = None
        self.first_word_s = 0.0

    def start(self) -> None:
        """Load the model into memory: 30 s the first time, better spent before the first question."""
        self.tunnel.ensure()
        t0 = time.monotonic()
        c = http.client.HTTPConnection("127.0.0.1", self.tunnel.port, timeout=120)
        c.request("POST", "/api/generate", json.dumps(
            {"model": self.model, "keep_alive": "30m", "options": {"num_ctx": _CONTEXT}}))
        r = c.getresponse()
        body = r.read()
        c.close()
        if r.status != 200:
            raise RuntimeError(f"Ollama rejected {self.model}: {body[:200].decode(errors='replace')}")
        log.info("%s loaded in %.1f s", self.model, time.monotonic() - t0)

    def send(self, text: str) -> None:
        with self.lock:
            self.turn += 1
            turn = self.turn
            self.messages.append({"role": "user", "content": text})
            self.messages = self.messages[-_KEPT_TURNS:]
            request = [{"role": "system", "content": self.prompt}, *self.messages]
        threading.Thread(target=self._reply, args=(turn, request), daemon=True, name="brain").start()

    def _reply(self, turn: int, request: list[dict]) -> None:
        said = ""
        t0 = time.monotonic()
        try:
            self.tunnel.ensure()
            c = http.client.HTTPConnection("127.0.0.1", self.tunnel.port, timeout=60)
            with self.lock:
                if turn != self.turn:
                    return
                self.connection = c
            c.request("POST", "/api/chat", json.dumps({
                "model": self.model, "messages": request, "stream": True, "think": False,
                "keep_alive": "30m", "options": {"num_ctx": _CONTEXT, "num_predict": 300, "temperature": 0.8}}))
            r = c.getresponse()
            if r.status != 200:
                raise RuntimeError(r.read()[:200].decode(errors="replace"))
            for line in r:
                chunk = json.loads(line)
                if "error" in chunk:
                    raise RuntimeError(chunk["error"])
                word = chunk.get("message", {}).get("content", "")
                if turn != self.turn:
                    break
                if word:
                    if not said:
                        self.first_word_s = time.monotonic() - t0
                        log.info("first word after %.2f s", self.first_word_s)
                    said += word
                    self.on_delta(word)
                if chunk.get("done"):
                    break
        except Exception as err:  # noqa: BLE001 - every network or model failure is reported the same way
            if turn == self.turn:
                self._remember(said)
                self.on_error(str(err))
                return
        finally:
            with self.lock:
                c, self.connection = self.connection if turn == self.turn else None, None
            if c is not None:
                c.close()
        self._remember(said)
        if turn == self.turn:
            self.on_done(said)

    def _remember(self, said: str) -> None:
        if said:
            with self.lock:
                self.messages.append({"role": "assistant", "content": said})

    def interrupt(self) -> None:
        with self.lock:
            self.turn += 1

    def answer_permission(self, *_args, **_kw) -> None:  # part of causette's interface, unused here
        pass

    def close(self) -> None:
        self.interrupt()
        self.tunnel.stop()
