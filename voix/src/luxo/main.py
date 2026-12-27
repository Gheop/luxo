"""Lampe vocale : écoute en continu, répond à voix haute et choisit des gestes.

L'oreille et la voix viennent de causette (annulation d'écho, transcription Cohere, Piper) ;
le cerveau est un modèle Ollama sur skynet. Le corps n'existe pas encore : ses gestes s'affichent.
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

# Avant d'importer causette : ne pas mélanger ses journaux et son aec.conf avec ceux de la lampe.
_ETAT = Path("~/.local/state/luxo").expanduser()
os.environ["XDG_STATE_HOME"] = str(_ETAT)

from causette import config, daemon  # noqa: E402

from .cerveau import SessionOllama, Tunnel  # noqa: E402
from .gestes import GESTES, Filtre  # noqa: E402

log = logging.getLogger("luxo")
RACINE = Path(__file__).resolve().parents[2]
DEFAUTS = {"hote": "skynet.local", "modele": "qwen3:14b", "nom": "Luxo", "surnoms": ["luxo", "la lampe"],
           "attention_s": 25, "mic": "", "haut_parleur": "", "silence_ms": 700}

CONSIGNE = """\
Tu es {nom}, une lampe de bureau articulée et vivante, posée sur le bureau de l'utilisateur, en France. \
Tu parles français. Tu es curieuse, vive, un peu espiègle, jamais servile.
Tes réponses sont lues à voix haute : 1 ou 2 phrases courtes, sans liste, sans emoji, sans mise en forme. \
Ce que tu reçois vient d'une transcription automatique qui peut contenir des erreurs : devine le sens.
Commence chaque réponse par un seul geste entre crochets, choisi parmi : {gestes}. \
Exemple : [curieux] Ah bon, raconte !
Tu ne vois rien pour l'instant et tu ne peux agir sur rien d'autre que ta tête et ta lumière : \
dis-le simplement si on te le demande, n'invente jamais ce que tu verrais.
Ne termine pas chaque réponse par une question.
"""


def _detourne_sorties_natives() -> None:
    """CrispASR écrit des centaines de lignes en C sur la sortie standard : elles vont au journal."""
    journal = os.open(config.STATE_DIR / "natif.log", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    sys.stdout = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(journal, 1)
    os.dup2(journal, 2)
    os.close(journal)


class Corps:
    """Corps simulé. Le pilote des servos aura la même interface."""

    def geste(self, nom: str) -> None:
        print(f"  \033[35m↷ {nom}\033[0m ({GESTES[nom]})", flush=True)

    def etat(self, etat: str) -> None:
        voyant = {"loading": "chargement…", "listening": "j'écoute", "thinking": "je réfléchis"}.get(etat)
        if voyant:
            print(f"  \033[90m· {voyant}\033[0m", flush=True)


class Lampe(daemon.Daemon):
    def __init__(self, reglages: dict, corps: Corps):
        cfg = config.Config(mic_device=reglages["mic"], speaker_device=reglages["haut_parleur"],
                            silence_ms=reglages["silence_ms"], wait_s=60.0, max_utterance_s=30.0)
        self.r = reglages
        self.corps = corps
        self.filtre = Filtre()
        self.fini = False
        self.dernier_echange = 0.0
        self.fin_phrase = 0.0
        self.latences: list[float] = []
        noms = "|".join(re.escape(n) for n in sorted(reglages["surnoms"], key=len, reverse=True))
        self.appel = re.compile(rf"\b(?:{noms})\b", re.IGNORECASE)
        self.cerveau = SessionOllama(
            Tunnel(reglages["hote"]), reglages["modele"],
            CONSIGNE.format(nom=reglages["nom"], gestes=", ".join(GESTES)),
            self._on_delta, self._on_reply, self._on_error)
        super().__init__(cfg)

    def _session(self, name: str):
        self.sessions[name] = self.cerveau
        return self.cerveau

    def set_state(self, state: str) -> None:
        avant = self.state
        super().set_state(state)
        if state != avant:
            self.corps.etat(state)
        if state == "transcribing":
            self.fin_phrase = time.monotonic()
        # Causette se rendort après un silence ; une lampe garde l'oreille ouverte.
        if state == "idle" and avant and not self.fini:
            threading.Timer(0.3, self._reprend).start()

    def _reprend(self) -> None:
        if not self.fini and self.state == "idle" and self.loaded.is_set():
            self.start_listening()

    def user_turn(self, text: str) -> None:
        appelee = bool(self.appel.search(text))
        if not appelee and time.monotonic() - self.dernier_echange > self.r["attention_s"]:
            print(f"  \033[90m(pas pour moi : {text})\033[0m", flush=True)
            self.set_state("idle")
            return
        print(f"\033[1mtoi\033[0m   {text}", flush=True)
        self.filtre = Filtre()
        super().user_turn(text)

    def _on_delta(self, delta: str) -> None:
        self._joue(*self.filtre.ajoute(delta))

    def _on_reply(self, text: str) -> None:
        self._joue(*self.filtre.fin())
        print(f"\033[1;33m{self.r['nom'].lower()}\033[0m  {Filtre._separe(text)[0].strip()}", flush=True)
        super()._on_reply(text)

    def _joue(self, paroles: str, gestes: list[str]) -> None:
        for g in gestes:
            self.corps.geste(g)
        if paroles:
            self.speaker.feed(paroles)

    def _on_speech_start(self) -> None:
        if self.fin_phrase:
            delai = time.monotonic() - self.fin_phrase
            self.latences.append(delai)
            print(f"  \033[90m· voix {delai:.2f} s après la fin de ta phrase "
                  f"(+ {self.cfg.silence_ms / 1000:.1f} s de silence)\033[0m", flush=True)
            self.fin_phrase = 0.0
        super()._on_speech_start()

    def _on_speech_done(self) -> None:
        self.dernier_echange = time.monotonic()
        super()._on_speech_done()

    def _on_error(self, message: str) -> None:
        print(f"  \033[31m! {message}\033[0m", flush=True)
        super()._on_error(message)

    def shutdown(self) -> None:
        self.fini = True
        super().shutdown()


def regle(chemin: Path) -> dict:
    lus = tomllib.loads(chemin.read_text()) if chemin.exists() else {}
    if inconnus := set(lus) - set(DEFAUTS):
        sys.exit(f"{chemin} : réglage inconnu {', '.join(sorted(inconnus))}")
    return DEFAUTS | lus


def main() -> None:
    p = argparse.ArgumentParser(description="Parle à la lampe. Ctrl+C pour quitter.")
    p.add_argument("--config", type=Path, default=RACINE / "luxo.toml")
    p.add_argument("--clavier", action="store_true", help="écrire au lieu de parler (la lampe répond à voix haute)")
    p.add_argument("--erreurs", action="store_true", help="laisser les messages d'erreur à l'écran")
    a = p.parse_args()
    reglages = regle(a.config)
    config.STATE_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=config.STATE_DIR / "luxo.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not a.erreurs:
        _detourne_sorties_natives()
    # Les événements JSON de causette sont destinés à son extension GNOME.
    daemon.emit = lambda ev, **d: log.error("%s", d.get("message")) if ev == "error" else None
    lampe = Lampe(reglages, Corps())
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        if a.clavier:
            lampe.cfg.auto_listen = lampe.cfg.barge_in = False
            lampe.set_state("loading")
            lampe.speaker.load()
            lampe.claude.start()
            lampe._reprend = lambda: None
            lampe.set_state("idle")
            for ligne in sys.stdin:
                if ligne.strip():
                    lampe.dernier_echange = time.monotonic()
                    lampe.interrupt()
                    lampe.user_turn(ligne.strip())
            while lampe.state not in ("idle",):
                time.sleep(0.05)
        else:
            print(f"Je me réveille. Dis « {lampe.r['nom']} » pour m'appeler, coupe-moi la parole quand tu veux.")
            lampe.preload()
            threading.Event().wait()
    except KeyboardInterrupt:
        print()
    finally:
        lampe.shutdown()
        if lampe.latences:
            m = sorted(lampe.latences)
            print(f"Délai médian avant la voix : {m[len(m) // 2]:.2f} s sur {len(m)} réponses")


if __name__ == "__main__":
    main()
