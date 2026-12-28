"""Texte aus baudland/lang/<sprache>.json. Fehlt ein Text, gilt Englisch."""
import json
from pathlib import Path

LANG_DIR = Path(__file__).resolve().parents[1] / "lang"
LANGUAGES = ("de", "en")


def load(directory=LANG_DIR):
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in Path(directory).glob("*.json")}


class Texts:
    def __init__(self, lang="de"):
        self.all = load()
        self.lang = lang

    def __call__(self, key, /, **values):
        text = self.all.get(self.lang, {}).get(key) or self.all["en"].get(key, key)
        return text.format(**values)

    def number(self, value):
        text = format(value, ",")
        return text.replace(",", ".") if self.lang == "de" else text
