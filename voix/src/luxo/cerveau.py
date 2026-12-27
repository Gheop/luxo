"""Conversation avec un modèle Ollama, avec la même interface que causette.claude.ClaudeSession."""

import http.client
import json
import logging
import subprocess
import threading
import time

from causette import procs

log = logging.getLogger(__name__)
_PORT_TUNNEL = 11435
_CONTEXTE = 8192  # doit être le même au chargement et en conversation, sinon Ollama recharge le modèle
_TOURS_GARDES = 24  # messages gardés en mémoire, hors consigne


class Tunnel:
    """Ollama n'écoute que sur skynet lui-même : on passe par ssh plutôt que de l'ouvrir au réseau."""

    def __init__(self, hote: str):
        self.hote = hote
        self.port = _PORT_TUNNEL if hote else 11434
        self.proc: subprocess.Popen | None = None
        self.verrou = threading.Lock()

    def assure(self) -> None:
        if not self.hote:
            return
        with self.verrou:
            if self.proc is None or self.proc.poll() is not None:
                # ControlPath=none : sinon le tunnel se greffe sur une connexion partagée et lui survit.
                self.proc = procs.spawn(
                    ["ssh", "-N", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "ControlPath=none",
                     "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
                     "-L", f"127.0.0.1:{self.port}:127.0.0.1:11434", self.hote],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            limite = time.monotonic() + 8
            while time.monotonic() < limite:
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
            raise ConnectionError(f"{self.hote} ne répond pas : machine éteinte, ou Ollama arrêté")

    def ferme(self) -> None:
        procs.stop(self.proc, timeout=0.5)
        self.proc = None


class SessionOllama:
    def __init__(self, tunnel: Tunnel, modele: str, consigne: str, on_delta, on_done, on_error):
        self.tunnel, self.modele, self.consigne = tunnel, modele, consigne
        self.on_delta, self.on_done, self.on_error = on_delta, on_done, on_error
        self.messages: list[dict] = []
        self.tour = 0  # changer ce numéro fait abandonner la réponse en cours
        self.verrou = threading.Lock()
        self.connexion: http.client.HTTPConnection | None = None
        self.premier_mot_s = 0.0

    def start(self) -> None:
        """Charge le modèle en mémoire : 30 s la première fois, autant les payer avant la première question."""
        self.tunnel.assure()
        t0 = time.monotonic()
        c = http.client.HTTPConnection("127.0.0.1", self.tunnel.port, timeout=120)
        c.request("POST", "/api/generate", json.dumps(
            {"model": self.modele, "keep_alive": "30m", "options": {"num_ctx": _CONTEXTE}}))
        r = c.getresponse()
        corps = r.read()
        c.close()
        if r.status != 200:
            raise RuntimeError(f"Ollama a refusé {self.modele} : {corps[:200].decode(errors='replace')}")
        log.info("%s chargé en %.1f s", self.modele, time.monotonic() - t0)

    def send(self, texte: str) -> None:
        with self.verrou:
            self.tour += 1
            tour = self.tour
            self.messages.append({"role": "user", "content": texte})
            self.messages = self.messages[-_TOURS_GARDES:]
            demande = [{"role": "system", "content": self.consigne}, *self.messages]
        threading.Thread(target=self._repond, args=(tour, demande), daemon=True, name="cerveau").start()

    def _repond(self, tour: int, demande: list[dict]) -> None:
        dit = ""
        t0 = time.monotonic()
        try:
            self.tunnel.assure()
            c = http.client.HTTPConnection("127.0.0.1", self.tunnel.port, timeout=60)
            with self.verrou:
                if tour != self.tour:
                    return
                self.connexion = c
            c.request("POST", "/api/chat", json.dumps({
                "model": self.modele, "messages": demande, "stream": True, "think": False,
                "keep_alive": "30m", "options": {"num_ctx": _CONTEXTE, "num_predict": 300, "temperature": 0.8}}))
            r = c.getresponse()
            if r.status != 200:
                raise RuntimeError(r.read()[:200].decode(errors="replace"))
            for ligne in r:
                bout = json.loads(ligne)
                if "error" in bout:
                    raise RuntimeError(bout["error"])
                mot = bout.get("message", {}).get("content", "")
                if tour != self.tour:
                    break
                if mot:
                    if not dit:
                        self.premier_mot_s = time.monotonic() - t0
                        log.info("premier mot en %.2f s", self.premier_mot_s)
                    dit += mot
                    self.on_delta(mot)
                if bout.get("done"):
                    break
        except Exception as err:  # noqa: BLE001 - toute panne du réseau ou du modèle se dit de la même façon
            if tour == self.tour:
                self._retient(dit)
                self.on_error(str(err))
                return
        finally:
            with self.verrou:
                c, self.connexion = self.connexion if tour == self.tour else None, None
            if c is not None:
                c.close()
        self._retient(dit)
        if tour == self.tour:
            self.on_done(dit)

    def _retient(self, dit: str) -> None:
        if dit:
            with self.verrou:
                self.messages.append({"role": "assistant", "content": dit})

    def interrupt(self) -> None:
        with self.verrou:
            self.tour += 1

    def answer_permission(self, *_args, **_kw) -> None:  # interface de causette, sans objet ici
        pass

    def close(self) -> None:
        self.interrupt()
        self.tunnel.ferme()
