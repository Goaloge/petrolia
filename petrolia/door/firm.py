"""Bildschirme fuer Firma (Personal, Vertraege, Transport), Intrige (Boerse, Politik, Sabotage) und Zeitung."""
from baudland.door.screen import BLACK, GREY, LCYAN, LGREEN, LRED, WHITE, YELLOW, clean

from .. import company as c
from .. import engine as e

PAPER = ("joined", "found", "well", "dry", "accident", "bankrupt", "hired", "contract", "default", "pipeline",
         "donation", "inspection", "sabotage", "scandal", "crisis", "glut", "storm", "strike")
STAFF_KEYS = "1234567890"


class FirmScreens:
    def submenu(self, picture, menu, rows, screens):
        while True:
            self.refresh()
            self.picture(picture, self.head(), self.t(menu), rows)
            key = self.choice("123q")
            if key == "q":
                return
            screens[int(key) - 1]()

    def firm(self):
        self.submenu("buero", "menu.firm", [(19, self.t("firm.line"), WHITE)],
                     (self.staff, self.contracts, self.transport))

    def intrigue(self):
        self.submenu("hinterzimmer", "menu.intrigue", [(11, self.t("intrigue.line"), WHITE)],
                     (self.market, self.politics, self.sabotage))

    # ------------------------------------------------ Firma

    def staff(self):
        while True:
            self.refresh()
            rows = [(10, self.t("staff.columns"), LCYAN)]
            for i, (ident, (role, name, fee, wage)) in enumerate(c.STAFF.items()):
                owner = self.world["staff"].get(ident)
                state = self.t("staff.mine") if owner == self.name else clean(owner or self.t("staff.free"))
                rows.append((11 + i, "[%s] %-14s %-14s %8s %6s  %s" % (
                    STAFF_KEYS[i], name, self.t("role." + role), self.money(c.hire_cost(self.world, ident)),
                    self.money(wage), state[:16]), LGREEN if owner == self.name else WHITE))
            self.picture("personal", self.head(), self.t("menu.staff"), rows)
            key = self.choice(STAFF_KEYS + "q")
            if key == "q":
                return
            ident = list(c.STAFF)[STAFF_KEYS.index(key)]
            if self.world["staff"].get(ident) == self.name:
                if self.confirm("staff.sure"):
                    self.act(c.fire, ident)
            elif self.act(c.hire, ident):
                self.message = self.t("staff.hired", who=c.STAFF[ident][1])

    def contracts(self):
        while True:
            self.refresh()
            offers, mine = self.world["offers"][:3], self.player["contracts"]
            rows = [(10, self.t("contract.offers"), LCYAN)]
            for i, o in enumerate(offers):
                rows.append((11 + i, self.t("contract.offer", n=i + 1, buyer=o["buyer"],
                                            barrels=self.t.number(o["barrels"]), price="%.2f" % o["price"],
                                            weeks=o["due"] - self.world["day"]), WHITE))
            rows.append((15, self.t("contract.mine") if mine else self.t("contract.none"), LCYAN))
            for i, o in enumerate(mine):
                rows.append((16 + i, self.t("contract.line", n=i + 4, buyer=o["buyer"],
                                            done=self.t.number(o["done"]), barrels=self.t.number(o["barrels"]),
                                            weeks=o["due"] - self.world["day"]), YELLOW))
            rows.append((20, self.t("tank.fill", oil=self.t.number(self.player["oil"]),
                                    size=self.t.number(e.capacity(self.player))), GREY))
            self.picture("vertraege", self.head(), self.t("menu.contracts"), rows)
            key = self.choice("123456q")
            if key == "q":
                return
            n = int(key) - 1
            if n < 3 and n < len(offers):
                self.act(c.accept, offers[n]["no"])
            elif n >= 3 and n - 3 < len(mine):
                self.act(c.deliver, n - 3)

    def transport(self):
        while True:
            self.refresh()
            p = self.player
            way = c.transport(p)
            line = p["pipeline"]
            state = self.t("pipe." + (line if line in ("", "ok", "broken") else "building") if line else "pipe.none")
            rows = [(11, self.t("transport.now", way=self.t("way." + way), cost="%.2f" % c.freight(p)), YELLOW),
                    (13, self.t("transport.rail", cost=self.money(c.RAIL_COST)), WHITE),
                    (14, self.t("transport.pipe", cost=self.money(c.PIPE_COST)), WHITE), (16, state, GREY)]
            self.picture("bahn", self.head(), self.t("menu.transport"), rows)
            key = self.choice("123q")
            if key == "q":
                return
            self.act((c.build_rail, c.build_pipeline, c.repair_pipeline)[int(key) - 1])

    # ------------------------------------------------ Intrige

    def market(self):
        while True:
            self.refresh()
            rows = [(11, self.t("sale.price", price="%.2f" % self.world["price"]), YELLOW),
                    (12, self.t("future.how"), GREY)]
            for i, f in enumerate(self.player["futures"]):
                rows.append((14 + i, self.t("future.up" if f["rising"] else "future.down",
                                            barrels=self.t.number(f["barrels"]), at="%.2f" % f["at"],
                                            weeks=f["due"] - self.world["day"]), WHITE))
            self.picture("boerse", self.head(), self.t("menu.market"), rows)
            key = self.choice("12q")
            if key == "q":
                return
            barrels = self.number(self.t("future.ask"))
            if barrels:
                self.act(c.future, barrels, key == "1")

    def rivals(self, picture, question):
        """Gegner waehlen; None = zurueck."""
        others = [p for p in e.ranking(self.world) if p["name"] != self.name][:8]
        rows = [(10, self.t(question), LCYAN)]
        for i, p in enumerate(others):
            rows.append((11 + i, "[%d] %-18s %3d %16s" % (
                i + 1, clean(p["name"]), len(p["wells"]), self.money(e.worth(self.world, p))), WHITE))
        self.picture(picture, self.head(), self.t("menu.pick"), rows)
        key = self.choice("".join(str(i + 1) for i in range(len(others))) + "q")
        return None if key == "q" else others[int(key) - 1]["name"]

    def politics(self):
        while True:
            self.refresh()
            rows = [(11, self.t("politics.influence", n=self.player["influence"]), YELLOW),
                    (13, self.t("politics.donate"), WHITE), (14, self.t("politics.inspect"), WHITE)]
            self.picture("amt", self.head(), self.t("menu.politics"), rows)
            key = self.choice("12q")
            if key == "q":
                return
            if key == "1":
                self.act(c.donate)
            else:
                victim = self.rivals("amt", "politics.who")
                if victim and self.act(c.inspect, victim):
                    self.message = self.t("politics.done")

    def sabotage(self):
        self.refresh()
        if self.friendly:
            self.message = self.t("error.friendly")
            return
        victim = self.rivals("hinterzimmer", "sabotage.who")
        if not victim:
            return
        rows = [(11 + i, self.t("sabotage." + kind, cost=self.money(c.SABOTAGE[kind][0])), WHITE)
                for i, kind in enumerate(("rig", "tank", "pipeline"))]
        rows.append((15, self.t("sabotage.warn"), LRED))
        self.picture("hinterzimmer", self.head(), self.t("menu.sabotage"), rows)
        key = self.choice("123q")
        if key == "q" or not self.confirm("sabotage.sure"):
            return
        result = []
        kind = ("rig", "tank", "pipeline")[int(key) - 1]
        if self.act(lambda w, p: result.append(c.sabotage(w, p, victim, kind))):
            success, caught = result[0]
            self.message = self.t("sabotage.%s%s" % ("yes" if success else "no", "_caught" if caught else ""))

    # ------------------------------------------------ Zeitung

    def headline(self, event):
        data = dict(event["data"])
        data["name"] = clean(event["player"])
        if "parcel" in data:
            data["parcel"] = e.parcel_name(data["parcel"])
        if "what" in data:
            data["what"] = self.t("target." + data["what"])
        if "barrels" in data:
            data["barrels"] = self.t.number(data["barrels"])
        return self.t("paper." + event["kind"], **data)

    def newspaper(self):
        self.refresh()
        events = [x for x in self.world["events"] if x["kind"] in PAPER][-9:]
        rows = [(10, self.t("paper.head", week=self.world["day"], price="%.2f" % self.world["price"]), YELLOW)]
        rows += [(11 + i, self.t("paper.line", week=x["day"], text=self.headline(x)), WHITE if i == 0 else GREY)
                 for i, x in enumerate(reversed(events))]
        self.picture("zeitung", self.head(), self.t("press_key"), rows)
        self.term.key()
