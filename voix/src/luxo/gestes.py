"""Gestes choisis par le modèle, écrits entre crochets dans sa réponse : « [curieux] Ah bon ? »."""

import re

# Nom donné au modèle -> geste de animations/gestes.json.
GESTES = {
    "oui": "nod", "non": "headshake", "curieux": "curious", "content": "happy",
    "rire": "laugh", "triste": "caring", "timide": "shy", "surpris": "surprised", "perplexe": "confused",
    "salut": "greeting", "cherche": "scanning", "fatigue": "sleepy", "etire": "stretching",
    "danse": "dance_groove",
}
_BALISE = re.compile(r"\[\s*([^\[\]\n]{1,24}?)\s*\]")
_ACCENTS = str.maketrans("éèêàâîïôûùç", "eeeaaiiouuc")


class Filtre:
    """Sépare gestes et paroles dans un texte qui arrive par morceaux."""

    def __init__(self):
        self.reste = ""

    def ajoute(self, morceau: str) -> tuple[str, list[str]]:
        texte = self.reste + morceau
        self.reste = ""
        # Une balise coupée en deux attend la suite ; un crochet isolé finit par être dit.
        debut = texte.rfind("[")
        if debut >= 0 and "]" not in texte[debut:] and len(texte) - debut < 28:
            texte, self.reste = texte[:debut], texte[debut:]
        return self._separe(texte)

    def fin(self) -> tuple[str, list[str]]:
        texte, self.reste = self.reste, ""
        return self._separe(texte)

    @staticmethod
    def _separe(texte: str) -> tuple[str, list[str]]:
        gestes = []

        def note(m: re.Match) -> str:
            nom = m.group(1).lower().translate(_ACCENTS)
            if nom in GESTES:
                gestes.append(nom)
            return ""  # une balise inconnue ne doit pas être lue à voix haute

        return _BALISE.sub(note, texte), gestes
