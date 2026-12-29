"""Ablauf eines Anrufs. Tasten sind Ziffern und Q, damit sie in jeder Sprache gleich sind."""
import hashlib
import time
from pathlib import Path

from .screen import BLACK, BLUE, BROWN, CYAN, DGREY, GREEN, GREY, LCYAN, LGREEN, LRED, MAGENTA, RED, \
    WHITE, YELLOW, at, clean, fit

from .. import engine as e
from .firm import FirmScreens
from .i18n import Texts

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "art" / "spiel"
ITEMS = ("pipe", "bit", "casing", "mud", "cement", "pump", "spare")


def help_pages(lang):
    """[(Titel, Zeilen)] aus lang/help.<sprache>.txt; neue Seiten beginnen mit ##."""
    pages = []
    for line in (ROOT / "lang" / ("help.%s.txt" % lang)).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            pages.append((line[3:], []))
        elif pages:
            pages[-1][1].append(line)
    return pages


class Session(FirmScreens):
    def __init__(self, store, term, caller, art=ART, friendly=False, pause=0.25):
        self.friendly, self.pause = friendly, pause
        self.store, self.term, self.caller, self.art = store, term, caller, Path(art)
        self.t = Texts(caller.lang if caller.lang in ("de", "en") else "de")
        self.key = hashlib.sha256(caller.name.strip().lower().encode("utf-8")).hexdigest()
        self.name, self.world, self.message = None, None, ""

    # ------------------------------------------------ Speicher

    def refresh(self):
        with self.store.turn() as world:
            self.world = world

    def act(self, action, *args):
        """Eine Handlung in eigener Transaktion; Regelverstoesse werden zur Meldung."""
        with self.store.turn() as world:
            self.world = world
            player = world["players"].get(self.name)
            if player is None:
                self.term.write(at(0, 21, fit(self.t("new_season"), 79), YELLOW))
                self.term.key()
                raise SystemExit(0)
            try:
                action(world, player, *args)
                return True
            except e.RuleError as error:
                self.message = self.t("error." + error.key, cost=self.money(error.data.get("cost", 0)),
                                      cement=error.data.get("cement", 0), stage=error.data.get("stage", 0))
                return False

    @property
    def player(self):
        return self.world["players"][self.name]

    # ------------------------------------------------ Anzeige und Eingabe

    def money(self, value):
        return "$" + self.t.number(int(value))

    def picture(self, name, title, menu, rows=(), keep=False):
        """Bild, Kopfzeile, Textzeilen [(y, text, farbe)], Menue und die letzte Meldung."""
        out = [(self.art / (name + ".ans")).read_bytes().decode("cp437")]
        if keep:                            # nur uebermalen, sonst flackert es beim Wandern mit den Pfeilen
            out[0] = out[0].replace("\x1b[2J", "")
        out.append(at(4, 0, fit(title, 72, "center"), WHITE, BLACK))
        for y, text, fg in rows:
            out.append(at(2, y, fit(text, 76), fg))
        out.append(at(1, 23, fit(menu, 78, "center"), WHITE))
        if self.message:
            out.append(at(2, 21, fit(self.message, 76), LRED))
            self.message = ""
        self.term.write("".join(out) + "\x1b[0m")

    def table(self, title, menu, rows):
        """Reine Textseite; rows: [(x, y, text, fg, bg)]."""
        out = ["\x1b[0m\x1b[2J", at(0, 0, " " * 80, WHITE, BLACK), at(0, 0, "▓▒░", CYAN, BLACK),
               at(4, 0, fit(title, 72, "center"), WHITE, BLACK), at(77, 0, "░▒▓", CYAN, BLACK),
               at(0, 22, "▀" * 80, BLUE)]
        out += [at(*row) for row in rows]
        out.append(at(1, 23, fit(menu, 78, "center"), WHITE))
        if self.message:
            out.append(at(2, 21, fit(self.message, 76), LRED))
            self.message = ""
        self.term.write("".join(out) + "\x1b[0m")

    def choice(self, allowed):
        while True:
            key = self.term.key().lower()
            if key and key in allowed:
                return key

    def map_input(self, text, selected):
        """Pfeil ('UP' ...), Aktionsziffer oder Q sofort, sonst eine Eingabe wie C4 mit der Eingabetaste."""
        self.term.write(at(2, 22, " " * 76) + at(2, 22, clean(text) + " ", LGREEN))   # Zeile 21 bleibt fuer Meldungen
        typed = ""
        while True:
            ch = self.term.key()
            if ch in ("UP", "DOWN", "LEFT", "RIGHT"):
                return ch
            if not typed and (ch.lower() == "q" or (selected is not None and ch and ch in "1234")):
                return ch.lower()
            if ch == "\r":
                return typed.strip().lower()
            if ch == "\b" and typed:
                typed = typed[:-1]
                self.term.write("\b \b")
            elif len(ch) == 1 and ch.isprintable() and len(typed) < 4:
                typed += ch
                self.term.write(ch)

    def move(self, region, selected, arrow):
        """Nachbarparzelle in Pfeilrichtung, am Rand geht es auf der anderen Seite weiter."""
        if selected is None:
            return region[2]
        cols, rows = len(region[8][0]), len(region[8])
        row, col = divmod(selected - region[2], cols)
        dr, dc = {"UP": (-1, 0), "DOWN": (1, 0), "LEFT": (0, -1), "RIGHT": (0, 1)}[arrow]
        return region[2] + (row + dr) % rows * cols + (col + dc) % cols

    def line(self, text, limit=16):
        self.term.write(at(2, 21, " " * 76) + at(2, 21, clean(text) + " ", LGREEN))
        typed = ""
        while True:
            ch = self.term.key()
            if ch == "\r":
                return typed.strip()
            if ch == "\b":
                if typed:
                    typed = typed[:-1]
                    self.term.write("\b \b")
            elif len(ch) == 1 and ch.isprintable() and len(typed) < limit:     # Pfeile zaehlen nicht
                typed += ch
                self.term.write(ch)

    def number(self, text, default=None):
        typed = self.line(text, 9)
        if not typed:
            return default
        return int(typed) if typed.isdigit() else None

    def confirm(self, key):
        return self.line(self.t(key)).lower() in ("j", "y")

    def animate(self, frames, title):
        for name in frames:
            self.picture(name, title, "", [])
            time.sleep(self.pause)

    def head(self):
        p = self.player
        return self.t("head", day=self.world["day"], last=e.SEASON_DAYS, cash=self.money(p["cash"]),
                      actions=p["actions"])

    def news_text(self, entry):
        key, data = entry
        values = dict(data)
        if "items" in values:
            values["items"] = ", ".join(self.t("item." + i) for i in values["items"])
        if "cost" in values:
            values["cost"] = self.money(values["cost"])
        return self.t("news." + key, **values)

    # ------------------------------------------------ Ablauf

    def run(self):
        self.refresh()
        self.picture("titel", self.t("title.head"), self.t("press_key"),
                     [(19, self.t("title.line"), LCYAN)])
        self.term.key()
        self.name = self.store.player_of(self.key)
        if self.name in self.world["players"] and self.caller.lang not in ("de", "en"):
            self.t.lang = self.world["players"][self.name].get("lang") or self.t.lang
        if self.name not in self.world["players"]:
            if e.over(self.world):
                return self.ranking()
            if self.caller.lang not in ("de", "en"):      # die BBS nennt keine Sprache
                self.picture("titel", "P E T R O L I A", "[1] Deutsch   [2] English", [])
                self.t.lang = "de" if self.choice("12") == "1" else "en"
            self.register()
        screens = {"1": self.land, "2": self.drilling, "3": self.shop, "4": self.tanks, "5": self.sales,
                   "6": self.bank, "7": self.firm, "8": self.intrigue, "9": self.newspaper, "0": self.ranking,
                   "t": self.news, "h": self.help}
        stormy = False
        while True:
            self.refresh()
            if self.name not in self.world["players"]:
                return
            if e.over(self.world):
                return self.ranking()
            rows = [(19 + i, self.news_text(n), WHITE if i == 0 else GREY)
                    for i, n in enumerate(reversed(self.player["news"][-2:]))]
            if not rows:
                rows = [(19, self.t("office.quiet"), GREY)]
            if not self.message:
                rows.append((21, self.t("menu.office"), WHITE))
            if self.world["storm"] == self.world["day"] and not stormy:
                stormy = True
                self.picture("sturm", self.head(), self.t("press_key"), [(19, self.t("storm.line"), LCYAN)])
                self.term.key()
            self.picture("buero", self.head(), self.t("menu.office2"), rows)
            key = self.choice("1234567890thq")
            if key == "q":
                return
            screens[key]()

    def register(self):
        default = clean(self.caller.name)[:16] or "Boss"
        self.picture("buero", self.t("register.head"), "", [(19, self.t("register.line"), WHITE)])
        while True:
            name = clean(self.line(self.t("register.ask", name=default))) or default
            with self.store.turn() as world:
                self.world = world
                try:
                    e.new_player(world, name)
                except e.RuleError:
                    self.message = self.t("error.name_taken")
                else:
                    world["players"][name]["lang"] = self.t.lang
                    self.store.remember(self.key, name)
                    self.name = name
                    return
            self.picture("buero", self.t("register.head"), "", [(19, self.t("register.line"), WHITE)])

    # ------------------------------------------------ Gelaende

    def cell(self, index):
        """Text und Farben der Marke einer Parzelle."""
        parcel, p = self.world["parcels"][index], self.player
        survey = p["surveys"].get(str(index))
        mark = "" if not survey else self.t("map.yes" if survey["oil"] else "map.no")
        if parcel["owner"] == self.name:
            if any(w["parcel"] == index for w in p["wells"]):
                return self.t("map.well"), WHITE, GREEN
            if p["rig"] and p["rig"]["parcel"] == index:
                return self.t("map.rig"), WHITE, MAGENTA
            if parcel["drilled"]:
                return self.t("map.dry"), DGREY, BLACK
            return mark or self.t("map.mine"), WHITE, BLUE
        if parcel["owner"]:
            return self.t("map.taken"), WHITE, RED
        if parcel["drilled"]:
            return self.t("map.dry"), DGREY, BLACK
        return mark, WHITE, BLACK             # frei: kein Schild, die Landschaft bleibt sichtbar

    def free_in(self, region):
        return sum(1 for p in self.world["parcels"][region[2]:region[2] + region[3]]
                   if not p["owner"] and not p["drilled"])

    def land(self):
        """Weltkarte: Land waehlen."""
        while True:
            self.refresh()
            rows = []
            for n, region in enumerate(e.REGIONS):
                locked = region[4] > self.player["stage"]
                text = "%d %-10s %s" % (n + 1, self.t("region." + region[0]),
                                        self.t("world.locked", stage=region[4]) if locked
                                        else self.t("world.free", free=self.free_in(region), total=region[3]))
                rows.append((n, text, DGREY if locked else WHITE))
            self.picture("welt", self.t("world.head"), self.t("menu.world"), [])
            self.term.write("".join(at(2 + 39 * (n % 2), 19 + n // 2, fit(text, 37), fg) for n, text, fg in rows))
            key = self.choice("123456q")
            if key == "q" or self.region_map(e.REGIONS[int(key) - 1]):
                return

    def spot(self, region, index):
        """Spalte, Zeile und Breite einer Parzelle auf der Landkarte."""
        cols = len(region[8][0])
        row, col = divmod(index - region[2], cols)
        width, height = 80 // cols, 18 // len(region[8])
        return col * width, 1 + row * height, width

    def pick(self, region, typed):
        """Eingabe wie C4 oder S2 in einen Parzellenindex uebersetzen, sonst None."""
        if region[0] == "nordsee":
            return region[2] + int(typed[1]) - 1 if len(typed) == 2 and typed[0] == "s" and typed[1] in "12345678" else None
        if len(typed) == 2 and typed[0] in "abcdefgh" and typed[1] in "123456":
            return region[2] + (int(typed[1]) - 1) * e.COLS + "abcdefgh".index(typed[0])
        return None

    def region_map(self, region):
        """True: zurueck ins Buero (die Bohrung wurde gezeigt), sonst zur Weltkarte."""
        selected, drawn = None, False
        while True:
            self.refresh()
            self.picture("land_" + region[0], self.head(), "", [], keep=drawn)
            drawn = True
            out = []
            sea = region[0] == "nordsee"
            for index in range(region[2], region[2] + region[3]):
                x, y, width = self.spot(region, index)
                text, fg, bg = self.cell(index)
                name = e.parcel_name(index).split()[-1]
                row, col = divmod(index - region[2], len(region[8][0]))
                edge = sea or row == 0 or col == 0          # Koordinaten nur am Rand (A1..H1, A2..A6)
                label = " ".join(part for part in (name if edge or text else "", text) if part)
                if index == selected:
                    height, right = 18 // len(region[8]), min(x + width, 79)
                    line = "═" * (right - x - 1)
                    out.append(at(x, y, "╔" + line + "╗", WHITE, BLACK))
                    for step in range(1, height - 1):
                        out.append(at(x, y + step, "║", WHITE, BLACK) + at(right, y + step, "║", WHITE, BLACK))
                    out.append(at(x, y + height - 1, "╚" + line + "╝", WHITE, BLACK))
                    label, fg, bg = " %s " % name, BLACK, CYAN
                if label:
                    out.append(at(x + 1, y, label[:width - 1], fg, bg))
            name = self.t("region." + region[0])
            if selected is None:
                locked = region[4] > self.player["stage"]
                out.append(at(2, 19, fit("%s: %s" % (name, self.t("region.%s.text" % region[0])), 76), WHITE, BLACK))
                out.append(at(2, 20, fit(self.t("world.locked", stage=region[4]) if locked else self.t("map.legend"), 76),
                              LCYAN, BLACK))
                out.append(at(1, 23, fit(self.t("menu.region"), 78, "center"), WHITE, BLACK))
            else:
                parcel, survey = self.world["parcels"][selected], self.player["surveys"].get(str(selected))
                info = self.t("map.info", name="%s %s" % (name, e.parcel_name(selected).split()[-1]),
                              price=self.money(parcel["price"]), terrain=self.t("terrain." + e.terrain_of(selected)),
                              cost=self.money(e.drill_cost(selected)))
                report = self.t("map.nosurvey")
                if survey:
                    report = self.t("survey." + survey["kind"] + (".yes" if survey["oil"] else ".no"),
                                    depth=survey["depth"])
                out += [at(2, 19, fit(info, 76), WHITE, BLACK), at(2, 20, fit(report, 76), LCYAN, BLACK),
                        at(1, 23, fit(self.t("menu.parcel"), 78, "center"), WHITE, BLACK)]
            self.term.write("".join(out) + "\x1b[0m")
            typed = self.map_input(self.t("map.ask"), selected)
            if typed in ("UP", "DOWN", "LEFT", "RIGHT"):
                selected = self.move(region, selected, typed)
                continue
            if typed == "q" or (not typed and selected is None):
                return False
            picked = self.pick(region, typed)
            if picked is not None:
                selected = picked
            elif selected is None:
                self.message = self.t("map.how")
            elif typed == "1":
                self.act(e.buy_parcel, selected)
            elif typed in ("2", "3"):
                self.act(e.survey, selected, "air" if typed == "2" else "seismic")
            elif typed == "4":
                if self.act(e.start_drilling, selected):
                    self.drilling()
                    return True

    # ------------------------------------------------ Bohrung

    def drilling(self):
        animated = None
        while True:
            self.refresh()
            p = self.player
            rig = p["rig"]
            if not rig:
                self.picture("bohr_0", self.t("drill.none"), self.t("menu.back"),
                             [(19, self.t("drill.howto"), WHITE)])
                self.term.key()
                return
            title = self.t("drill.head", name=e.parcel_name(rig["parcel"]))
            stock = p["stock"]
            status = self.t("drill.status", depth=rig["depth"], tempo=self.t("tempo." + rig["tempo"]))
            goods = self.t("drill.stock", pipe=stock["pipe"], casing=stock["casing"], mud=stock["mud"],
                           bit=stock["bit"], wear=max(0, int(rig["wear"] / e.BIT_LIFE * 100)))
            if rig["found"]:
                if animated != rig["parcel"]:
                    animated = rig["parcel"]
                    self.animate(("sprudel_1", "sprudel_2"), self.t("drill.found_head"))
                self.picture("fund", self.t("drill.found_head"), self.t("menu.found"),
                             [(19, self.t("drill.found", depth=rig["depth"]), YELLOW),
                              (20, self.t("drill.need", cement=e.completion(rig["parcel"])[0], have=stock["cement"],
                                          pumps=e.completion(rig["parcel"])[1], pump=stock["pump"]), WHITE)])
                key = self.choice("1q")
                if key == "q":
                    return
                if self.act(e.complete):
                    self.message = self.t("drill.completed")
                    return self.tanks()
                continue
            picture = "plattform" if e.is_sea(rig["parcel"]) else "bohr_%d" % min(8, rig["depth"] * 8 // e.MAX_DEPTH)
            if rig["trouble"]:
                self.picture(picture, title, self.t("menu.trouble"),
                             [(19, self.t("trouble." + rig["trouble"], depth=rig["depth"]), LRED),
                              (20, goods, GREY)])
                key = self.choice("12q")
                if key == "q":
                    return
                if key == "1":
                    self.act(e.secure)
                elif self.act(e.push_on):
                    self.refresh()
                    if not self.player["rig"]:
                        fire = self.player["news"][-1][0] == "blowout"
                        if fire:
                            self.animate(("brand_1", "brand_2") * 3, title)
                        self.picture("brand_1" if fire else "trocken", title, self.t("press_key"),
                                     [(19, self.news_text(self.player["news"][-1]), LRED)])
                        self.term.key()
                        return
                continue
            self.picture(picture, title, self.t("menu.drill"), [(19, status, WHITE), (20, goods, GREY)])
            key = self.choice("1234q")
            if key == "q":
                return
            if key in "123":
                tempo = ("gentle", "normal", "hard")[int(key) - 1]
                self.act(lambda w, pl: e.set_tempo(pl, tempo))
            else:
                if self.line(self.t("drill.sure")).lower() in ("j", "y") and self.act(e.abandon):
                    self.picture("trocken", title, self.t("press_key"), [(19, self.t("drill.given_up"), WHITE)])
                    self.term.key()
                    return

    # ------------------------------------------------ Einkauf, Tanks, Verkauf, Bank

    def shop(self):
        while True:
            self.refresh()
            p = self.player
            rows = [(10, self.t("shop.columns"), LCYAN)]
            for i, item in enumerate(ITEMS):
                rows.append((11 + i, "[%d] %-18s %10s %8d %10d" % (
                    i + 1, self.t("item." + item), self.money(e.price_of(self.world, item)), p["stock"][item],
                    p["orders"].get(item, 0)), WHITE))
            rows.append((19, self.t("shop.hint"), GREY))
            self.picture("haendler", self.head(), self.t("menu.shop"), rows)
            key = self.choice("1234567q")
            if key == "q":
                return
            item = ITEMS[int(key) - 1]
            count = self.number(self.t("shop.count", item=self.t("item." + item)))
            if not count:
                continue
            express = self.line(self.t("shop.express")).lower() in ("j", "y")
            if self.act(e.order, item, count, express):
                self.message = self.t("shop.here" if express else "shop.tomorrow")

    def tank_picture(self):
        p = self.player
        return "tank_%d" % min(4, (p["oil"] * 4 + e.capacity(p) - 1) // e.capacity(p))

    def tanks(self):
        while True:
            self.refresh()
            p = self.player
            rows = [(10, self.t("tank.fill", oil=self.t.number(p["oil"]), size=self.t.number(e.capacity(p))), WHITE)]
            if p["tank_ready"]:
                rows.append((11, self.t("tank.building", days=p["tank_ready"] - self.world["day"]), YELLOW))
            elif p["tank"] + 1 < len(e.TANKS):
                size, cost, days = e.TANKS[p["tank"] + 1]
                rows.append((11, self.t("tank.offer", size=self.t.number(size), cost=self.money(cost), days=days), GREY))
            rows.append((13, self.t("tank.wells") if p["wells"] else self.t("tank.nowells"), LCYAN))
            for i, well in enumerate(p["wells"][:6]):
                state = self.t("well.broken") if well["broken"] else self.t("well.ok", rate=self.t.number(e.rate(well)))
                rows.append((14 + i, self.t("well.line", n=i + 1, name=e.parcel_name(well["parcel"]),
                                            left=self.t.number(well["left"]), state=state),
                             LRED if well["broken"] else WHITE))
            self.picture(self.tank_picture(), self.head(), self.t("menu.tank"), rows)
            key = self.choice("12q")
            if key == "q":
                return
            if key == "1":
                self.act(e.upgrade_tank)
            else:
                broken = [i for i, w in enumerate(p["wells"]) if w["broken"]]
                if broken:
                    self.act(e.repair, broken[0])
                else:
                    self.message = self.t("error.not_broken")

    def sales(self):
        while True:
            self.refresh()
            p = self.player
            rows = [(11, self.t("sale.price", price="%.2f" % self.world["price"]), YELLOW),
                    (12, self.t("tank.fill", oil=self.t.number(p["oil"]), size=self.t.number(e.capacity(p))), WHITE),
                    (13, self.t("sale.value", value=self.money(p["oil"] * self.world["price"])), GREY),
                    (15, self.t("sale.hint"), GREY)]
            self.picture(self.tank_picture(), self.head(), self.t("menu.sale"), rows)
            if self.choice("1q") == "q":
                return
            count = self.number(self.t("sale.count"), p["oil"])
            if count is not None:
                before = p["cash"]
                if self.act(e.sell, count):
                    self.message = self.t("sale.done", money=self.money(self.player["cash"] - before))

    def bank(self):
        while True:
            self.refresh()
            p = self.player
            rows = [(11, self.t("bank.cash", cash=self.money(p["cash"])), WHITE),
                    (12, self.t("bank.debt", debt=self.money(p["debt"]), limit=self.money(e.limit(p))), WHITE),
                    (13, self.t("bank.costs", interest=self.money(p["debt"] * e.INTEREST),
                                crew=self.money(e.upkeep(p))), GREY),
                    (14, self.t("bank.worth", worth=self.money(e.worth(self.world, p))), YELLOW)]
            self.picture("bank", self.head(), self.t("menu.bank"), rows)
            key = self.choice("12q")
            if key == "q":
                return
            amount = self.number(self.t("bank.amount"))
            if amount:
                self.act(lambda w, pl: (e.borrow if key == "1" else e.repay)(pl, amount))

    # ------------------------------------------------ Lesen

    def news(self):
        self.refresh()
        rows = [(2, 2 + i, fit(self.news_text(n), 76), WHITE if i == 0 else GREY, BLACK)
                for i, n in enumerate(reversed(self.player["news"]))]
        self.table(self.t("news.head"), self.t("press_key"), rows or [(2, 2, self.t("office.quiet"), GREY, BLACK)])
        self.term.key()

    def ranking(self):
        self.refresh()
        rows = [(8, 2, self.t("rank.columns"), LCYAN, BLACK)]
        for i, p in enumerate(e.ranking(self.world)[:15]):
            rows.append((8, 3 + i, "%2d.  %-18s %6d %16s" % (i + 1, clean(p["name"]), len(p["wells"]),
                                                            self.money(e.worth(self.world, p))),
                         YELLOW if p["name"] == self.name else WHITE, BLACK))
        self.table(self.t("rank.over" if e.over(self.world) else "rank.head"), self.t("press_key"), rows)
        self.term.key()

    def help(self):
        pages = help_pages(self.t.lang)
        keys = "".join(str(i + 1) for i in range(len(pages)))
        while True:
            rows = [(8, 3 + i * 2, "[%d]  %s" % (i + 1, title), WHITE, BLACK) for i, (title, _) in enumerate(pages)]
            self.table(self.t("help.head"), self.t("menu.help"), rows)
            key = self.choice(keys + "q")
            if key == "q":
                return
            n = int(key) - 1
            while n < len(pages):                  # Eingabe blaettert weiter, Q zurueck zum Inhalt
                title, lines = pages[n]
                self.table("%s  (%d/%d)" % (title, n + 1, len(pages)), self.t("menu.page"),
                           [(2, 2 + i, fit(line, 77), WHITE, BLACK) for i, line in enumerate(lines)])
                if self.term.key().lower() == "q":
                    break
                n += 1
