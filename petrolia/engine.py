"""Regeln von Etappe 1. Die Welt ist ein JSON-faehiges dict; Anzeige und Speicher liegen woanders.
Ein Echttag ist eine Spielwoche. Alle Zahlen sind Startwerte."""
import random

from . import RULES_VERSION
from .regions import REGIONS, TERRAIN, TOTAL, region_of, terrain_of

COLS, ROWS = 8, 6
LAND = COLS * ROWS
SEA = 8                                           # Seebloecke S1..S8 ab Index LAND
PLATFORM = 150000
SEASON_DAYS = 84
ACTIONS = 12
START_CASH, START_DEBT, BASE_LIMIT = 200000, 80000, 200000
INTEREST = 0.008                                  # je Spielwoche
CREW, WELL_UPKEEP = 900, 250
MAX_DEPTH = 2600
TANKS = (None, (2000, 0, 0), (8000, 25000, 1), (30000, 90000, 2), (120000, 300000, 5))   # Fassung, Preis, Bauzeit
MATERIAL = {"pipe": 1800, "bit": 3500, "casing": 1200, "mud": 500, "cement": 1400, "pump": 16000, "spare": 2500}
EXPRESS = 1.5
CEMENT_PER_WELL = 4
TEMPO = {"gentle": (150, 0.6, 1.0, 0.03), "normal": (250, 1.0, 1.0, 0.08), "hard": (400, 1.7, 1.5, 0.20)}
#        Meter je Nacht, Meisselverschleiss je 100 m, Spuelung je 100 m, Risiko je Nacht
SURVEYS = {"air": (2000, 1, 0.68), "seismic": (9000, 2, 0.88)}
BIT_LIFE = 8.0                                    # Verschleisspunkte je Meissel


class RuleError(Exception):
    def __init__(self, key, **data):
        super().__init__(key)
        self.key, self.data = key, data


def rng(world, *what):
    return random.Random(":".join(str(x) for x in (world["seed"], world["day"]) + what))


def is_sea(index):
    return LAND <= index < LAND + SEA


def parcel_name(index):
    if is_sea(index):
        return "S%d" % (index - LAND + 1)
    region = region_of(index)
    index -= region[2]
    return region[1] + "%s%d" % ("ABCDEFGH"[index % COLS], index // COLS + 1)


def sea_blocks(seed):
    """Teuer, aber gross: etwa jeder zweite Block traegt Oel."""
    r = random.Random("sea:%d" % seed)
    return [{"price": r.randrange(50, 101) * 1000, "owner": None, "depth": r.randrange(14, 25) * 100,
             "reserve": r.randrange(120, 320) * 1000 if r.random() < 0.55 else 0, "drilled": False}
            for _ in range(SEA)]


def land_parcels(seed, region):
    """Parzellen eines neuen Landes: neun Lagerstaetten, Kern plus Nachbarn."""
    key, factor, size_factor, deeper, grid = region[0], region[5], region[6], region[7], region[8]
    r = random.Random("land:%d:%s" % (seed, key))
    parcels = [{"price": int(r.randrange(4, 15) * factor) * 1000, "owner": None, "depth": 0, "reserve": 0,
                "drilled": False} for _ in range(region[3])]
    for _ in range(9):
        x, y = r.randrange(COLS), r.randrange(ROWS)
        depth, size = r.randrange(9, 21) * 100 + deeper, r.randrange(20, 90) * 1000 * size_factor
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            if 0 <= x + dx < COLS and 0 <= y + dy < ROWS and ((dx, dy) == (0, 0) or r.random() < 0.45):
                p = parcels[(y + dy) * COLS + x + dx]
                p["depth"] = min(MAX_DEPTH - 100, depth + TERRAIN[grid[y + dy][x + dx]][2] + r.choice((-100, 0, 0, 100)))
                p["reserve"] = int(size * (1.0 if (dx, dy) == (0, 0) else 0.55))
    return parcels


def upgrade(world):
    """Aeltere Spielstaende um die neuen Felder ergaenzen."""
    if len(world["parcels"]) == LAND:
        world["parcels"] += sea_blocks(world["seed"])
    for region in REGIONS:
        if len(world["parcels"]) == region[2]:
            world["parcels"] += land_parcels(world["seed"], region)
    for key, value in (("staff", {}), ("offers", []), ("storm", 0)):
        world.setdefault(key, value)
    for p in world["players"].values():
        for key, value in (("stage", 1), ("contracts", []), ("futures", []), ("rail", False), ("pipeline", ""),
                           ("influence", 0), ("hit_day", 0), ("closed", 0), ("joined", 1), ("bot", "")):
            p.setdefault(key, value)
    return world


def new_world(seed, origin="local"):
    r = random.Random(seed)
    parcels = [{"price": r.randrange(4, 15) * 1000, "owner": None, "depth": 0, "reserve": 0, "drilled": False}
               for _ in range(COLS * ROWS)]
    for _ in range(9):                            # Lagerstaetten: Kern plus Nachbarn
        x, y = r.randrange(COLS), r.randrange(ROWS)
        depth, size = r.randrange(9, 23) * 100, r.randrange(20, 90) * 1000
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            if 0 <= x + dx < COLS and 0 <= y + dy < ROWS and ((dx, dy) == (0, 0) or r.random() < 0.45):
                p = parcels[(y + dy) * COLS + x + dx]
                p["depth"] = depth + r.choice((-100, 0, 0, 100))
                p["reserve"] = int(size * (1.0 if (dx, dy) == (0, 0) else 0.55))
    return upgrade({"seed": seed, "origin": origin, "day": 1, "price": 32.0, "parcels": parcels, "players": {},
                    "events": [], "seq": 0})


def log(world, kind, player, **data):
    """Ereignisformat fuer den spaeteren Verbund: eindeutige Kennung, Herkunft, Regelversion."""
    world["seq"] += 1
    world["events"].append({"id": "%s-%d-%d" % (world["origin"], world["seed"], world["seq"]),
                            "origin": world["origin"], "seq": world["seq"], "rv": RULES_VERSION,
                            "day": world["day"], "kind": kind, "player": player, "data": data})
    del world["events"][:-600]


def new_player(world, name):
    if name in world["players"]:
        raise RuleError("name_taken")
    player = {"name": name, "cash": START_CASH, "debt": START_DEBT, "actions": ACTIONS,
              "stock": {k: 0 for k in MATERIAL}, "orders": {}, "tank": 1, "tank_ready": 0, "oil": 0,
              "rig": None, "wells": [], "surveys": {}, "news": [], "lost": 0}
    world["players"][name] = player
    player["joined"] = world["day"]
    upgrade(world)
    log(world, "joined", name)
    return player


def note(player, key, **data):
    player["news"].append([key, data])
    del player["news"][:-12]


def act(player, cost):
    if player["actions"] < cost:
        raise RuleError("no_actions")
    player["actions"] -= cost


def pay(player, amount):
    if player["cash"] < amount:
        raise RuleError("no_money", cost=amount)
    player["cash"] -= amount


def over(world):
    return world["day"] > SEASON_DAYS


# ---------------------------------------------------------------- Gelaende

def buy_parcel(world, player, index):
    parcel = world["parcels"][index]
    company.need(world, player, region_of(index)[4])
    if parcel["owner"]:
        raise RuleError("taken")
    if player["actions"] < 1:
        raise RuleError("no_actions")
    pay(player, parcel["price"])
    act(player, 1)
    parcel["owner"] = player["name"]
    log(world, "parcel", player["name"], parcel=index)


def survey(world, player, index, kind):
    cost, points, accuracy = SURVEYS[kind]
    old = player["surveys"].get(str(index))
    if old and (old["kind"] == kind or old["kind"] == "seismic"):
        raise RuleError("surveyed")
    if player["actions"] < points:
        raise RuleError("no_actions")
    pay(player, cost)
    act(player, points)
    parcel, r = world["parcels"][index], rng(world, "survey", index, kind, player["name"])
    oil = parcel["reserve"] > 0
    if company.role(world, player, "geologist"):
        accuracy += 0.08
    says = oil if r.random() < accuracy else not oil
    depth = 0
    if says and kind == "seismic":
        depth = (parcel["depth"] or r.randrange(9, 23) * 100) + r.choice((-100, 0, 100))
    player["surveys"][str(index)] = {"kind": kind, "oil": says, "depth": depth}
    return player["surveys"][str(index)]


# ---------------------------------------------------------------- Material

def price_of(world, item):
    """Haendlerpreise schwanken taeglich um bis zu 15 Prozent."""
    return int(round(MATERIAL[item] * (0.85 + 0.3 * rng(world, "price", item).random()), -1))


def order(world, player, item, count, express=False):
    if count < 1:
        raise RuleError("amount")
    cost = int(price_of(world, item) * count * (EXPRESS if express else 1))
    if player["actions"] < 1:
        raise RuleError("no_actions")
    pay(player, cost)
    act(player, 1)
    target = player["stock"] if express else player["orders"]
    target[item] = target.get(item, 0) + count
    return cost


# ---------------------------------------------------------------- Bohren

def start_drilling(world, player, index):
    parcel = world["parcels"][index]
    if parcel["owner"] != player["name"]:
        raise RuleError("not_yours")
    if player["rig"]:
        raise RuleError("rig_busy")
    if parcel["drilled"]:
        raise RuleError("drilled")
    if player["actions"] < 1:
        raise RuleError("no_actions")
    company.need(world, player, region_of(index)[4])
    pay(player, drill_cost(index))
    act(player, 1)
    player["rig"] = {"parcel": index, "depth": 0, "tempo": "normal", "wear": 0.0, "used": 0,
                     "trouble": None, "found": False}


def drill_cost(index):
    return PLATFORM if is_sea(index) else 3000 + TERRAIN[terrain_of(index)][0]


def set_tempo(player, tempo):
    if not player["rig"]:
        raise RuleError("no_rig")
    player["rig"]["tempo"] = tempo


def free_pipe(player):
    """Das Gestaenge im Loch kommt ins Lager zurueck, abgenutztes (jeder zehnte Satz) nicht."""
    used = player["rig"]["used"]
    player["stock"]["pipe"] += used - used // 10


def abandon(world, player):
    rig = player["rig"]
    if not rig:
        raise RuleError("no_rig")
    world["parcels"][rig["parcel"]]["drilled"] = True
    free_pipe(player)
    player["rig"] = None
    log(world, "dry", player["name"], parcel=rig["parcel"], depth=rig["depth"])


def secure(world, player):
    """Nach einer Panne: Geld, Zeit und Spuelung, dafuer sicher weiter."""
    rig = player["rig"]
    if not rig or not rig["trouble"]:
        raise RuleError("no_trouble")
    if player["actions"] < 2:
        raise RuleError("no_actions")
    if rig["trouble"] == "gas" and player["stock"]["mud"] < 3:
        raise RuleError("need_mud")
    pay(player, 6000)
    act(player, 2)
    if rig["trouble"] == "gas":
        player["stock"]["mud"] -= 3
    rig["trouble"] = None


def push_on(world, player):
    """Die Panne ignorieren: meist geht es gut, sonst brennt es."""
    rig = player["rig"]
    if not rig or not rig["trouble"]:
        raise RuleError("no_trouble")
    act(player, 1)
    bad = rng(world, "push", player["name"], rig["depth"]).random() < 0.3
    if not bad:
        rig["trouble"] = None
        return True
    damage = 40000 if rig["trouble"] == "gas" else 15000
    player["cash"] -= damage
    note(player, "blowout" if rig["trouble"] == "gas" else "lost_hole", cost=damage)
    log(world, "accident", player["name"], parcel=rig["parcel"])
    world["parcels"][rig["parcel"]]["drilled"] = True
    player["rig"] = None                                    # Loch und Gestaenge sind verloren
    return False


def completion(index):
    """(Zement, Pumpen), auf See doppelt."""
    return (CEMENT_PER_WELL * 2, 2) if is_sea(index) else (CEMENT_PER_WELL, 1)


def complete(world, player):
    """Fund verrohren und Pumpe aufsetzen."""
    rig = player["rig"]
    if not rig or not rig["found"]:
        raise RuleError("no_find")
    stock = player["stock"]
    cement, pumps = completion(rig["parcel"])
    if stock["cement"] < cement or stock["pump"] < pumps:
        raise RuleError("need_completion", cement=cement)
    act(player, 1)
    stock["cement"] -= cement
    stock["pump"] -= pumps
    parcel = world["parcels"][rig["parcel"]]
    player["wells"].append({"parcel": rig["parcel"], "left": parcel["reserve"], "broken": False})
    parcel["drilled"] = True
    free_pipe(player)
    player["rig"] = None
    log(world, "well", player["name"], parcel=player["wells"][-1]["parcel"])


def drill_night(world, player):
    rig = player["rig"]
    if not rig or rig["trouble"] or rig["found"]:
        return
    stock, parcel = player["stock"], world["parcels"][rig["parcel"]]
    meters, wear, mud, risk = TEMPO[rig["tempo"]]
    if company.role(world, player, "driller"):
        wear, risk = wear * 0.8, risk * 0.6
    risk *= TERRAIN[terrain_of(rig["parcel"])][1]
    r = rng(world, "drill", player["name"], rig["depth"])
    done = 0
    while done < meters:
        step = 50
        hundred = (rig["depth"] // 100) + 1
        if rig["depth"] % 100 == 0:                         # neuer 100-m-Abschnitt
            need_mud = 1 if mud <= 1 or hundred % 2 else 2
            lack = [k for k, n in (("pipe", 1), ("casing", 1), ("mud", need_mud)) if stock[k] < n]
            if not stock["bit"] and rig["wear"] <= 0:
                lack.append("bit")
            if lack:
                note(player, "lack", items=lack, depth=rig["depth"])
                break
            stock["pipe"] -= 1
            stock["casing"] -= 1
            stock["mud"] -= need_mud
            rig["used"] += 1
        if rig["wear"] <= 0:
            if not stock["bit"]:
                note(player, "lack", items=["bit"], depth=rig["depth"])
                break
            stock["bit"] -= 1
            rig["wear"] = BIT_LIFE
        rig["depth"] += step
        rig["wear"] -= wear * step / 100.0
        done += step
        if parcel["reserve"] and rig["depth"] >= parcel["depth"]:
            rig["found"] = True
            note(player, "found", parcel=parcel_name(rig["parcel"]), depth=rig["depth"])
            log(world, "found", player["name"], parcel=rig["parcel"], depth=rig["depth"])
            return
        if rig["depth"] >= MAX_DEPTH:
            note(player, "bottom", parcel=parcel_name(rig["parcel"]))
            abandon(world, player)
            return
    if done and r.random() < risk:
        rig["trouble"] = r.choice(("gas", "bit", "stuck"))
        if rig["trouble"] == "bit":
            rig["wear"] = 0
        note(player, "trouble_" + rig["trouble"], depth=rig["depth"])


# ---------------------------------------------------------------- Foerdern, Tank, Markt, Bank

def capacity(player):
    return TANKS[player["tank"]][0]


def rate(well):
    return min(well["left"], max(100, int(well["left"] * 0.012)))


def well_upkeep(index):
    if is_sea(index):
        return 2500
    return WELL_UPKEEP + (750 if region_of(index)[0] == "sibirien" else 0)


def upkeep(player):
    return CREW + sum(well_upkeep(w["parcel"]) for w in player["wells"])


def upgrade_tank(world, player):
    if player["tank_ready"]:
        raise RuleError("building")
    if player["tank"] + 1 >= len(TANKS):
        raise RuleError("tank_max")
    _, cost, days = TANKS[player["tank"] + 1]
    if player["actions"] < 1:
        raise RuleError("no_actions")
    pay(player, cost)
    act(player, 1)
    player["tank_ready"] = world["day"] + days


def sell(world, player, barrels):
    if barrels < 1 or barrels > player["oil"]:
        raise RuleError("amount")
    act(player, 1)
    price = world["price"]
    each = max(10.0, price - barrels / 8000.0) * (1.04 if company.role(world, player, "trader") else 1.0)
    money = int(barrels * (each - company.freight(player)))
    player["oil"] -= barrels
    player["cash"] += money
    world["price"] = max(18.0, price - barrels / 4000.0)
    log(world, "sold", player["name"], barrels=barrels)
    return money


def repair(world, player, index):
    well = player["wells"][index]
    if not well["broken"]:
        raise RuleError("not_broken")
    if player["stock"]["spare"] < 1:
        raise RuleError("need_spare")
    act(player, 1)
    player["stock"]["spare"] -= 1
    well["broken"] = False


def limit(player):
    return BASE_LIMIT + 30000 * len(player["wells"])


def borrow(player, amount):
    if amount < 1 or player["debt"] + amount > limit(player):
        raise RuleError("limit", cost=max(0, limit(player) - player["debt"]))
    player["debt"] += amount
    player["cash"] += amount


def repay(player, amount):
    if amount < 1 or amount > player["debt"]:
        raise RuleError("amount")
    pay(player, amount)
    player["debt"] -= amount


def worth(world, player):
    value = player["cash"] - player["debt"] + player["oil"] * int(world["price"])
    value += sum(p["price"] for p in world["parcels"] if p["owner"] == player["name"] and not p["drilled"])
    value += sum(int(w["left"] * world["price"] * 0.12) for w in player["wells"])
    value += sum(TANKS[i][1] for i in range(1, player["tank"] + 1)) // 2
    goods = dict(player["stock"])
    for k, n in player["orders"].items():
        goods[k] = goods.get(k, 0) + n
    value += sum(f["margin"] for f in player.get("futures", ()))
    value += company.PIPE_COST // 2 if player.get("pipeline") else 0
    return value + sum(MATERIAL[k] * n for k, n in goods.items()) // 2


def ranking(world):
    return sorted(world["players"].values(), key=lambda p: -worth(world, p))


# ---------------------------------------------------------------- Nacht

def bankrupt(world, player):
    note(player, "bankrupt")
    log(world, "bankrupt", player["name"])
    for parcel in world["parcels"]:
        if parcel["owner"] == player["name"]:
            parcel["owner"] = None
    player.update(cash=60000, debt=60000, stock={k: 0 for k in MATERIAL}, orders={}, tank=1, tank_ready=0,
                  oil=0, rig=None, wells=[], lost=player["lost"] + 1, contracts=[], futures=[], rail=False,
                  pipeline="", influence=0, stage=1)
    for ident, owner in list(world["staff"].items()):
        if owner == player["name"]:
            del world["staff"][ident]


def next_day(world):
    upgrade(world)
    world["day"] += 1
    r = rng(world, "market")
    swing = r.gauss(0, 1.6) + (32 - world["price"]) * 0.12
    if r.random() < 0.05:
        swing += r.choice((-7, 8))
    world["price"] = round(min(55.0, max(18.0, world["price"] + swing)), 2)
    company.world_events(world)
    if world["offers"] and world["day"] % 3 == 0:
        world["offers"].pop(0)
    company.new_offers(world)
    for player in list(world["players"].values()):
        player["actions"] = ACTIONS
        for item, count in player["orders"].items():
            player["stock"][item] += count
        player["orders"] = {}
        if player["tank_ready"] and world["day"] >= player["tank_ready"]:
            player["tank"], player["tank_ready"] = player["tank"] + 1, 0
            note(player, "tank_done", size=capacity(player))
        for well in player["wells"]:
            if well["broken"] or not well["left"] or player["closed"] >= world["day"]:
                continue
            if is_sea(well["parcel"]) and world["storm"] == world["day"]:
                note(player, "storm", parcel=parcel_name(well["parcel"]))
                continue
            flow = rate(well)
            well["left"] -= flow
            space = capacity(player) - player["oil"]
            player["oil"] += min(flow, space)
            if flow > space:
                note(player, "overflow", barrels=flow - space)
            if rng(world, "pump", player["name"], well["parcel"]).random() < 0.05:
                well["broken"] = True
                note(player, "pump", parcel=parcel_name(well["parcel"]))
        drill_night(world, player)
        company.night(world, player)
        player["cash"] -= upkeep(player) + int(player["debt"] * INTEREST)
        if player["cash"] < 0:                              # die Bank springt ein, mit Aufschlag
            player["debt"] += int(-player["cash"] * 1.1)
            note(player, "overdraft", cost=-player["cash"])
            player["cash"] = 0
        if player["debt"] > limit(player) * 1.25:
            bankrupt(world, player)
        company.stage(world, player)
    bots.play(world)


from . import bots, company  # noqa: E402  (beide brauchen die Regeln oben)
