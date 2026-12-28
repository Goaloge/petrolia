#!/usr/bin/env python3
"""Petrolia in eine Phosphor-BBS einbauen (oder dort aktualisieren). Der Spielstand bleibt erhalten.

    python3 tools/install_petrolia.py /pfad/zur/BBS/instance
"""
import json
import shutil
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
LAUNCHER = '''"""Start aus der BBS: python petrolia_door.py --dropfile ..."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from petrolia.door.__main__ import main

main()
'''


def install(instance, key="P"):
    instance = Path(instance).resolve()
    config = instance / "config" / "doors.json"
    if not (instance / "config" / "bbs.json").is_file():
        raise SystemExit("Keine Phosphor-Instanz: %s" % instance)
    doors = json.loads(config.read_text(encoding="utf-8")) if config.exists() else []
    other = [d for d in doors if str(d.get("key", "")).upper() == key and d.get("name") != "Petrolia"]
    if other:
        raise SystemExit("Die Taste %s ist schon an %r vergeben." % (key, other[0].get("name")))
    target = instance / "doors" / "petrolia"
    for part in ("baudland", "petrolia"):
        shutil.rmtree(target / part, ignore_errors=True)
    shutil.copytree(SOURCE / "baudland", target / "baudland", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(SOURCE / "petrolia", target / "petrolia", ignore=shutil.ignore_patterns(
        "__pycache__", "tests", "*.py[co]", "*.png", "*.cells.json", "*.md", "sheets", "out",
        "proben.py", "gemaelde.py", "maler.py"))
    launcher = target / "petrolia_door.py"
    launcher.write_text(LAUNCHER, encoding="utf-8")
    entry = {"key": key, "name": "Petrolia", "level": 10, "max_minutes": 30, "encoding": "utf8",
             "pty": False, "echo": False, "command": ["{python}", str(launcher), "--dropfile", "{door32}"]}
    if config.exists():
        backup = config.with_name("doors.json.vor-petrolia")
        if not backup.exists():
            shutil.copy2(config, backup)
    doors = [d for d in doors if d.get("name") != "Petrolia"] + [entry]
    config.write_text(json.dumps(doors, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print("Eingebaut in %s" % install(sys.argv[1]))
