#!/usr/bin/env python3
"""Baut das Zip fuer Dateibereiche und GitHub, immer mit FILE_ID.DIZ:  python3 tools/release.py"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from petrolia import __version__  # noqa: E402

# hoechstens 10 Zeilen zu 45 Zeichen, so lesen es alle BBSes
DIZ = """\
 ░▒▓ P E T R O L I A  v{version} ▓▒░
 Oil tycoon door game - Oelfirmen-Door
 Drill, pump, trade - and sabotage rivals!
 ANSI graphics, computer companies,
 offshore platforms, English + Deutsch
 DOOR32.SYS / DOOR.SYS / DORINFO1.DEF
 Python 3.9+  -  see INSTALL.md
"""
SINGLE = ("LICENSE", "petrolia_door.py", "tools/install_petrolia.py")
GUIDES = ("petrolia/INSTALL.md", "petrolia/INSTALL.en.md")       # im Zip ganz oben
PATTERNS = ("petrolia/*.py", "petrolia/door/*.py", "petrolia/lang/*", "petrolia/art/spiel/*.ans",
            "baudland/__init__.py", "baudland/door/__init__.py", "baudland/door/dropfile.py",      # nur die
            "baudland/door/terminal.py", "baudland/door/screen.py", "baudland/door/i18n.py")        # Door-Bausteine


def diz():
    text = DIZ.format(version=__version__)
    lines = text.splitlines()
    assert len(lines) <= 10 and max(map(len, lines)) <= 45, "FILE_ID.DIZ zu gross"
    return "\r\n".join(lines).encode("cp437") + b"\r\n"


def build(folder=ROOT / "dist"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / ("petro%s.zip" % __version__.replace(".", ""))        # 8.3 fuer alte Systeme
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("FILE_ID.DIZ", diz())
        for name in GUIDES:
            archive.write(ROOT / name, Path(name).name)
        files = [ROOT / n for n in SINGLE] + [p for pattern in PATTERNS for p in sorted(ROOT.glob(pattern))]
        for path in files:
            if path.is_file():
                archive.write(path, path.relative_to(ROOT).as_posix())
    return target


if __name__ == "__main__":
    print(build())
