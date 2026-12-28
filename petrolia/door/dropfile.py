"""DOOR32.SYS, DOOR.SYS und DORINFO1.DEF. Gelesen wird nur, was das Spiel braucht."""
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Caller:
    name: str                 # Erkennung des Benutzers in der BBS
    alias: str                # Vorschlag fuer den Spielnamen
    minutes: int = 60
    node: int = 1
    socket: int = -1          # Socket-Handle aus DOOR32.SYS, sonst stdin/stdout
    lang: str = ""            # Sprache, falls die BBS sie nennt (DOOR.JSON)
    charset: str = ""         # Zeichensatz des Anrufers, falls die BBS selbst umsetzt


def _number(text, default):
    try:
        return int(text.strip())
    except ValueError:
        return default


def _add_door_json(caller, path):
    """Phosphor legt neben die Dropfiles eine DOOR.JSON mit Sprache und Zeichensatz."""
    try:
        data = json.loads(path.read_bytes()[:16384].decode("cp437"))
        caller.lang = data.get("lang", "") if data.get("lang") in ("de", "en") else ""
        caller.charset = {"utf8": "utf-8", "cp437": "cp437"}.get(data.get("encoding"), "")
    except (OSError, ValueError, AttributeError, TypeError):
        pass


def parse(path):
    path = Path(path)
    raw = path.read_bytes()[:16384]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp437")
    lines = [line.strip() for line in text.splitlines()]

    def line(number):  # ab 1 gezaehlt, wie in den Beschreibungen der Formate
        return lines[number - 1] if number <= len(lines) else ""

    kind = path.name.lower()
    if kind == "door32.sys":
        name, alias = line(6), line(7)
        caller = Caller(name or alias, alias or name, _number(line(9), 60), _number(line(11), 1))
        # Handle 0 bis 2 sind stdin/stdout/stderr: manche BBSes (Phosphor mit Pipes) schreiben dort 0
        if _number(line(1), 0) == 2 and _number(line(2), 0) > 2:
            caller.socket = _number(line(2), -1)
    elif kind == "door.sys":
        name = line(10)
        caller = Caller(name, line(36) or name, _number(line(19), 60), _number(line(4), 1))
    elif kind.startswith("dorinfo"):
        name = ("%s %s" % (line(7), line(8))).replace("NLN", "").strip()
        caller = Caller(name, line(7) or name, _number(line(12), 60))
    else:
        raise ValueError("unbekanntes Dropfile: %s" % path.name)
    if not caller.name:
        raise ValueError("kein Benutzername in %s" % path.name)
    _add_door_json(caller, path.parent / "DOOR.JSON")
    return caller
