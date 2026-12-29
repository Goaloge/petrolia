import datetime
import json
import os
import re
import socket
import string
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from petrolia import engine as e
from petrolia.door.dropfile import Caller
from petrolia.door.game import ROOT, Session, help_pages
from petrolia.door.terminal import Hangup, Terminal
from petrolia.storage import Store


class Keys:
    """Spielt eine Tastenfolge ab und sammelt die Ausgabe."""

    def __init__(self, keys):
        self.keys, self.out = list(keys), []

    def key(self):
        if not self.keys:
            raise Hangup("done")
        return self.keys.pop(0)

    def write(self, text):
        self.out.append(text)


class Door(unittest.TestCase):
    def play(self, store, keys, lang="de"):
        caller = Caller("Tester", "Tester", 30)
        caller.lang = lang
        term = Keys(keys)
        try:
            Session(store, term, caller, pause=0).run()
        except Hangup:
            pass
        text = "".join(term.out)
        return text

    def test_first_week(self):
        now = [datetime.datetime(2026, 1, 1, 12)]
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "p.db", clock=lambda: now[0], seed=5)
            self.play(store, "x\r" + "11c3\r3\r1\r4\r" + "q" + "31" + "5\rj\r" + "qq")
            with store.turn() as world:
                player = world["players"]["Tester"]
                self.assertEqual(world["parcels"][18]["owner"], "Tester")
                self.assertEqual(player["rig"]["parcel"], 18)
                self.assertEqual(player["stock"]["pipe"], 5)
            now[0] += datetime.timedelta(days=1)
            for lang in ("de", "en"):
                out = self.play(store, "x" + "tx" + "h1xq9xq" + "0x9x" + "2q" + "4q" + "5q" + "6q" + "q", lang)
                self.assertNotRegex(out, r"(news|error|menu|help|drill|map|tank|shop|bank|sale|staff|contract|transport|pipe|future|politics|sabotage|paper|role|way|target|firm|storm)\.[a-z]+")
            store.close()

    def test_trouble_find_and_well(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "p.db", seed=5)
            self.play(store, "x\r" + "q")
            with store.turn() as world:
                player = world["players"]["Tester"]
                index = next(i for i, p in enumerate(world["parcels"]) if p["reserve"])
                e.buy_parcel(world, player, index)
                e.start_drilling(world, player, index)
                player["rig"].update(trouble="stuck", depth=900, used=9)
                player["stock"].update(cement=4, pump=1)
            self.assertIn("klemmt", self.play(store, "x" + "21" + "qq"))
            with store.turn() as world:
                self.assertIsNone(world["players"]["Tester"]["rig"]["trouble"])
                world["players"]["Tester"]["rig"]["found"] = True
                world["players"]["Tester"]["actions"] = 5
            out = self.play(store, "x" + "21" + "q" + "q")
            self.assertIn("Deine Quellen", out)
            with store.turn() as world:
                self.assertEqual(len(world["players"]["Tester"]["wells"]), 1)
                world["players"]["Tester"]["oil"] = 500
            self.play(store, "x" + "51\r" + "qq")
            with store.turn() as world:
                self.assertEqual(world["players"]["Tester"]["oil"], 0)
            store.close()

    def test_company_and_intrigue_screens(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "p.db", seed=5)
            self.play(store, "x\r" + "q")
            with store.turn() as world:
                me = world["players"]["Tester"]
                me.update(stage=3, cash=10 ** 6, oil=1500)
                e.next_day(world)
                rival = world["players"]["Lone Star AG"]
                rival.update(oil=1800, joined=-50)
                me["oil"] = 1500
            out = self.play(store, "x" + "7" + "1" + "1" + "q" + "2" + "1" + "4" + "q" + "3" + "12" + "q" + "q"
                            + "8" + "1" + "1" + "2000\r" + "q" + "2" + "1" + "2" + "1" + "q" + "3" + "12j\r" + "q"
                            + "9x" + "tx" + "1" + "2" + "s1\r" + "1\r" + "q\r" + "q" + "q")
            self.assertNotRegex(out, r"(news|error|menu|paper|staff|contract|future|sabotage|target)\.[a-z]+")
            with store.turn() as world:
                me = world["players"]["Tester"]
                self.assertEqual(world["staff"]["g1"], "Tester")
                self.assertEqual(len(me["contracts"]) , 1)
                self.assertEqual((me["pipeline"] != "", me["rail"], len(me["futures"])), (True, True, 1))
                self.assertEqual(world["parcels"][e.LAND]["owner"], "Tester")
            store.close()

    def test_every_country_map(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "p.db", seed=5)
            self.play(store, "x\r" + "q")
            keys = "".join("%d%s\rq\r" % (n + 1, "s2" if n == 1 else "b2") for n in range(len(e.REGIONS)))
            for lang in ("de", "en"):
                out = self.play(store, "x" + "1" + keys + "q" + "q", lang)
                self.assertNotRegex(out, r"(map|world|region|terrain)\.[a-z~.]+")
            store.close()

    def test_arrow_keys_move_over_the_map(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "p.db", seed=5)
            self.play(store, "x\r" + "q")
            # erster Pfeil waehlt A1, dann B1, B2, links A2, nach oben A1 und noch einmal oben A6
            self.play(store, list("x11") + ["RIGHT", "RIGHT", "DOWN", "LEFT", "UP", "UP"] + list("1qqq"))
            with store.turn() as world:
                self.assertEqual(world["parcels"][40]["owner"], "Tester")
            store.close()

    def test_terminal_reads_arrow_keys(self):
        here, there = socket.socketpair()
        term = Terminal(there.detach())
        here.sendall(b"\x1b[A\x1b[B\x1bOC\x1b[D\x1b[5~x\r")
        self.assertEqual([term.key() for _ in range(7)], ["UP", "DOWN", "RIGHT", "LEFT", "", "x", "\r"])
        term.close()
        here.close()

    def test_language_is_asked_and_remembered(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "p.db", seed=5)
            self.play(store, "x2\r" + "q", lang="")
            self.assertIn("All quiet", self.play(store, "x" + "q", lang=""))
            store.close()

    @unittest.skipIf(os.name == "nt", "pass_fds gibt es dort nicht")
    def test_launcher_with_socket_and_stdio(self):
        root = ROOT.parent
        with tempfile.TemporaryDirectory() as folder:
            here, there = socket.socketpair()
            lines = ["2", str(there.fileno()), "38400", "BBS", "1", "Sam Sysop", "Sam", "10", "30", "1", "1"]
            drop = Path(folder) / "door32.sys"
            drop.write_text("\r\n".join(lines))
            command = [sys.executable, "-B", str(root / "petrolia_door.py"), "--data", folder, "--dropfile", str(drop)]
            door = subprocess.Popen(command, pass_fds=(there.fileno(),), stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, cwd=folder)
            there.close()
            here.settimeout(10)
            self.assertIn(b"\x1b[", here.recv(4096))
            here.close()
            self.assertEqual(door.wait(timeout=10), 0)
            out = subprocess.run(command + ["--stdio"], input=b"", capture_output=True, cwd=folder, timeout=20)
            self.assertIn(b"\x1b[", out.stdout)

    def test_help_fits_the_screen(self):
        self.assertEqual(len(help_pages("de")), len(help_pages("en")))
        for lang in ("de", "en"):
            pages = help_pages(lang)
            self.assertEqual(len(pages), 9)
            for title, lines in pages:
                self.assertLessEqual(len(lines), 19, title)
                for line in [title] + lines:
                    line.encode("cp437")
                    self.assertLessEqual(len(line), 76, line)

    def test_languages_match(self):
        texts = {l: json.loads((ROOT / "lang" / (l + ".json")).read_text(encoding="utf-8")) for l in ("de", "en")}
        self.assertEqual(set(texts["de"]), set(texts["en"]))
        for key in texts["de"]:
            fields = [{f for _, f, _, _ in string.Formatter().parse(texts[l][key]) if f} for l in texts]
            self.assertEqual(fields[0], fields[1], key)
            for l in texts:
                texts[l][key].encode("cp437")
                self.assertLessEqual(len(texts[l][key]), 78, (l, key))

    def test_every_error_and_news_has_a_text(self):
        source = (ROOT / "engine.py").read_text(encoding="utf-8")
        de = json.loads((ROOT / "lang" / "de.json").read_text(encoding="utf-8"))
        for key in re.findall(r'RuleError\("(\w+)"', source):
            self.assertIn("error." + key, de)
        for key in re.findall(r'note\(player, "(\w+)"[,)]', source):
            self.assertIn("news." + key, de)


if __name__ == "__main__":
    unittest.main()
