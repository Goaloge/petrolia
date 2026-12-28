"""Start der Door:  python3 -m petrolia.door --dropfile door32.sys   oder   --local Name"""
import argparse
import configparser
import sys
from pathlib import Path

from baudland.door import dropfile
from baudland.door.terminal import Hangup, Terminal

from ..storage import Store
from .game import Session

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(prog="python3 -m petrolia.door")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dropfile")
    source.add_argument("--local", metavar="NAME")
    parser.add_argument("--data", default=str(ROOT / "data" / "petrolia"))
    parser.add_argument("--stdio", action="store_true", help="Socket-Handle aus dem Dropfile nicht benutzen")
    parser.add_argument("--lang", choices=("de", "en"), help="Sprache, sonst fragt das Spiel neue Spieler")
    args = parser.parse_args()
    try:
        caller = dropfile.parse(args.dropfile) if args.dropfile else dropfile.Caller(args.local, args.local, 120)
        data = Path(args.data)
        data.mkdir(parents=True, exist_ok=True)
        store = Store(data / "petrolia.db")
    except (OSError, ValueError) as error:
        sys.exit("Petrolia: %s" % error)
    ini = configparser.ConfigParser(inline_comment_prefixes=(";",))  # petrolia.ini, Abschnitt [game]
    ini.read(data / "petrolia.ini", encoding="utf-8")
    friendly = not ini.getboolean("game", "sabotage", fallback=True)
    if args.stdio:
        caller.socket = -1
    caller.lang = args.lang or ini.get("game", "language", fallback="") or caller.lang
    converted = caller.charset and caller.socket < 0
    term = Terminal(caller.socket, caller.minutes, force_charset="utf-8" if args.local or converted else None,
                    input_charset=caller.charset or None)
    try:
        Session(store, term, caller, friendly=friendly).run()
    except (Hangup, KeyboardInterrupt):
        pass  # alles ist schon gespeichert
    finally:
        try:
            term.write("\x1b[0m\r\n")
        except Hangup:
            pass
        term.close()
        store.close()


if __name__ == "__main__":
    main()
