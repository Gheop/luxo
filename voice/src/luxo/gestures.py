"""Gestures picked by the model, written in brackets in its reply: "[curieux] Ah bon ?"."""

import re

# Name given to the model (in French, like the conversation) -> gesture in animations/gestures.json.
GESTURES = {
    "oui": "nod", "non": "headshake", "curieux": "curious", "content": "happy",
    "rire": "laugh",
    "triste": "sad", "tendre": "caring", "fier": "proud", "timide": "shy", "surpris": "surprised", "perplexe": "confused",
    "salut": "greeting", "cherche": "scanning", "fatigue": "sleepy", "etire": "stretching",
    "danse": "dance_groove",
}
_TAG = re.compile(r"\[\s*([^\[\]\n]{1,24}?)\s*\]")
_ACCENTS = str.maketrans("éèêàâîïôûùç", "eeeaaiiouuc")


class Filter:
    """Split gestures from speech in a text that arrives in chunks."""

    def __init__(self):
        self.pending = ""

    def add(self, chunk: str) -> tuple[str, list[str]]:
        text = self.pending + chunk
        self.pending = ""
        # A tag cut in two waits for the rest; a lone bracket ends up being spoken.
        start = text.rfind("[")
        if start >= 0 and "]" not in text[start:] and len(text) - start < 28:
            text, self.pending = text[:start], text[start:]
        return self.split(text)

    def end(self) -> tuple[str, list[str]]:
        text, self.pending = self.pending, ""
        return self.split(text)

    @staticmethod
    def split(text: str) -> tuple[str, list[str]]:
        gestures = []

        def note(m: re.Match) -> str:
            name = m.group(1).lower().translate(_ACCENTS)
            if name in GESTURES:
                gestures.append(name)
            return ""  # an unknown tag must not be read aloud

        return _TAG.sub(note, text), gestures
