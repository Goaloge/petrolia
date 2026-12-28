"""Texte aus petrolia/lang/<sprache>.json. Fehlt ein Text, gilt Englisch."""
import json
from pathlib import Path

LANG_DIR = Path(__file__).resolve().parents[1] / "lang"


class Texts:
    def __init__(self, lang="de"):
        self.all = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in LANG_DIR.glob("*.json")}
        self.lang = lang

    def __call__(self, key, /, **values):
        text = self.all.get(self.lang, {}).get(key) or self.all["en"].get(key, key)
        return text.format(**values)

    def number(self, value):
        text = format(value, ",")
        return text.replace(",", ".") if self.lang == "de" else text
