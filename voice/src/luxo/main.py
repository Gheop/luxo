"""Voice lamp: listens all the time, answers aloud and picks gestures.

Its ears and voice come from causette (echo cancellation, Cohere transcription, Piper); its brain is
an Ollama model. The body does not exist yet: gestures are printed instead.
"""

import argparse
import logging
import os
import re
import signal
import sys
import threading
import time
import tomllib
from pathlib import Path

# Before importing causette: keep its logs and aec.conf apart from the lamp's.
_STATE = Path("~/.local/state/luxo").expanduser()
os.environ["XDG_STATE_HOME"] = str(_STATE)

from causette import config, daemon  # noqa: E402

from .brain import OllamaSession, Tunnel  # noqa: E402
from .gestures import GESTURES, Filter  # noqa: E402

log = logging.getLogger("luxo")
ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = {"host": "skynet.local", "model": "qwen3:14b", "name": "Luxo", "wake_words": ["luxo", "la lampe"],
           "attention_s": 25, "mic": "", "speaker": "", "silence_ms": 700}

PROMPT = """\
Tu es {name}, une lampe de bureau articulée et vivante, posée sur le bureau de l'utilisateur, en France. \
Tu parles français. Tu es curieuse, vive, un peu espiègle, jamais servile.
Tes réponses sont lues à voix haute : 1 ou 2 phrases courtes, sans liste, sans emoji, sans mise en forme. \
Ce que tu reçois vient d'une transcription automatique qui peut contenir des erreurs : devine le sens.
Commence chaque réponse par un seul geste entre crochets, choisi parmi : {gestures}. \
Exemple : [curieux] Ah bon, raconte !
Tu ne vois rien pour l'instant et tu ne peux agir sur rien d'autre que ta tête et ta lumière : \
dis-le simplement si on te le demande, n'invente jamais ce que tu verrais.
Ne termine pas chaque réponse par une question.
"""


def _redirect_native_output() -> None:
    """CrispASR prints hundreds of lines from C on standard output: send them to the log."""
    log_fd = os.open(config.STATE_DIR / "native.log", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    sys.stdout = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(log_fd, 1)
    os.dup2(log_fd, 2)
    os.close(log_fd)


class Body:
    """Simulated body. The servo driver will have the same interface."""

    def gesture(self, name: str) -> None:
        print(f"  \033[35m↷ {name}\033[0m ({GESTURES[name]})", flush=True)

    def state(self, state: str) -> None:
        label = {"loading": "loading…", "listening": "listening", "thinking": "thinking"}.get(state)
        if label:
            print(f"  \033[90m· {label}\033[0m", flush=True)


class Lamp(daemon.Daemon):
    def __init__(self, settings: dict, body: Body):
        cfg = config.Config(mic_device=settings["mic"], speaker_device=settings["speaker"],
                            silence_ms=settings["silence_ms"], wait_s=60.0, max_utterance_s=30.0)
        self.r = settings
        self.body = body
        self.filter = Filter()
        self.finished = False
        self.last_exchange = 0.0
        self.sentence_end = 0.0
        self.latencies: list[float] = []
        names = "|".join(re.escape(n) for n in sorted(settings["wake_words"], key=len, reverse=True))
        self.call = re.compile(rf"\b(?:{names})\b", re.IGNORECASE)
        self.brain = OllamaSession(
            Tunnel(settings["host"]), settings["model"],
            PROMPT.format(name=settings["name"], gestures=", ".join(GESTURES)),
            self._on_delta, self._on_reply, self._on_error)
        super().__init__(cfg)

    def _session(self, name: str):
        self.sessions[name] = self.brain
        return self.brain

    def set_state(self, state: str) -> None:
        before = self.state
        super().set_state(state)
        if state != before:
            self.body.state(state)
        if state == "transcribing":
            self.sentence_end = time.monotonic()
        # Causette goes back to sleep after a silence; a lamp keeps listening.
        if state == "idle" and before and not self.finished:
            threading.Timer(0.3, self._resume).start()

    def _resume(self) -> None:
        if not self.finished and self.state == "idle" and self.loaded.is_set():
            self.start_listening()

    def user_turn(self, text: str) -> None:
        called = bool(self.call.search(text))
        if not called and time.monotonic() - self.last_exchange > self.r["attention_s"]:
            print(f"  \033[90m(not for me: {text})\033[0m", flush=True)
            self.set_state("idle")
            return
        print(f"\033[1myou\033[0m   {text}", flush=True)
        self.filter = Filter()
        super().user_turn(text)

    def _on_delta(self, delta: str) -> None:
        self._play(*self.filter.add(delta))

    def _on_reply(self, text: str) -> None:
        self._play(*self.filter.end())
        print(f"\033[1;33m{self.r['name'].lower()}\033[0m  {Filter.split(text)[0].strip()}", flush=True)
        super()._on_reply(text)

    def _play(self, speech: str, gestures: list[str]) -> None:
        for g in gestures:
            self.body.gesture(g)
        if speech:
            self.speaker.feed(speech)

    def _on_speech_start(self) -> None:
        if self.sentence_end:
            delay = time.monotonic() - self.sentence_end
            self.latencies.append(delay)
            print(f"  \033[90m· voice {delay:.2f} s after the end of your sentence "
                  f"(+ {self.cfg.silence_ms / 1000:.1f} s of silence)\033[0m", flush=True)
            self.sentence_end = 0.0
        super()._on_speech_start()

    def _on_speech_done(self) -> None:
        self.last_exchange = time.monotonic()
        super()._on_speech_done()

    def _on_error(self, message: str) -> None:
        print(f"  \033[31m! {message}\033[0m", flush=True)
        super()._on_error(message)

    def shutdown(self) -> None:
        self.finished = True
        super().shutdown()


def load_settings(path: Path) -> dict:
    read = tomllib.loads(path.read_text()) if path.exists() else {}
    if unknown := set(read) - set(DEFAULTS):
        sys.exit(f"{path}: unknown setting {', '.join(sorted(unknown))}")
    return DEFAULTS | read


def main() -> None:
    p = argparse.ArgumentParser(description="Talk to the lamp. Ctrl+C to quit.")
    p.add_argument("--config", type=Path, default=ROOT / "luxo.toml", help="settings file")
    p.add_argument("--keyboard", action="store_true", help="type instead of talking (the lamp still answers aloud)")
    p.add_argument("--show-errors", action="store_true", help="keep error messages on screen")
    a = p.parse_args()
    settings = load_settings(a.config)
    config.STATE_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=config.STATE_DIR / "luxo.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not a.show_errors:
        _redirect_native_output()
    # Causette's JSON events are meant for its GNOME extension.
    daemon.emit = lambda ev, **d: log.error("%s", d.get("message")) if ev == "error" else None
    lamp = Lamp(settings, Body())
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        if a.keyboard:
            lamp.cfg.auto_listen = lamp.cfg.barge_in = False
            lamp.set_state("loading")
            lamp.speaker.load()
            lamp.claude.start()
            lamp._resume = lambda: None
            lamp.set_state("idle")
            for line in sys.stdin:
                if line.strip():
                    lamp.last_exchange = time.monotonic()
                    lamp.interrupt()
                    lamp.user_turn(line.strip())
            while lamp.state not in ("idle",):
                time.sleep(0.05)
        else:
            print(f"Waking up. Say \"{lamp.r['name']}\" to call me, and interrupt me whenever you like.")
            lamp.preload()
            threading.Event().wait()
    except KeyboardInterrupt:
        print()
    finally:
        lamp.shutdown()
        if lamp.latencies:
            m = sorted(lamp.latencies)
            print(f"Median delay before the voice: {m[len(m) // 2]:.2f} s over {len(m)} replies")


if __name__ == "__main__":
    main()
