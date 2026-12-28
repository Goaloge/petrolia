"""Etappe 2 und 3: Personal, Vertraege, Transport, Boerse, Politik, Sabotage, Ereignisse."""
from . import engine as e

# Kennung: (Rolle, Name, Handgeld, Lohn je Woche)
STAFF = {
    "g1": ("geologist", "Dr. Hanne Voss", 20000, 900), "g2": ("geologist", "Piet Moor", 12000, 600),
    "d1": ("driller", "Kalle Brandt", 18000, 1000), "d2": ("driller", "Big Joe", 11000, 700),
    "t1": ("trader", "Frau Seidel", 25000, 1100), "t2": ("trader", "Ray Cohen", 15000, 800),
    "l1": ("lawyer", "Dr. Falk", 22000, 1000), "l2": ("lawyer", "M. Dubois", 14000, 700),
    "s1": ("security", "Oberst Krahl", 20000, 1000), "s2": ("security", "Nadja Wolk", 13000, 700),
}
RAIL_COST, PIPE_COST, PIPE_DAYS = 20000, 150000, 3
FREIGHT = {"truck": 3.0, "rail": 1.2, "pipeline": 0.2}
BUYERS = ("Rheinchemie", "Nordheizung", "Stadtwerke Ost", "Delta Fuels", "Alpen Asphalt", "Hansa Reederei")
SABOTAGE = {"rig": (15000, 0.6), "tank": (25000, 0.5), "pipeline": (30000, 0.5)}
NEWBIE_DAYS = 10


def role(world, player, wanted):
    return any(owner == player["name"] and STAFF[i][0] == wanted for i, owner in world["staff"].items())


def stage(world, player):
    """1 Wildcatter, 2 Foerderfirma, 3 Gesellschaft. Einmal erreicht, bleibt die Stufe."""
    wells = len(player["wells"])
    now = 3 if wells >= 2 or e.worth(world, player) >= 700000 else 2 if wells else 1
    player["stage"] = max(player["stage"], now)
    return player["stage"]


def need(world, player, level):
    if stage(world, player) < level:
        raise e.RuleError("stage", stage=level)


# ---------------------------------------------------------------- Personal

def hire_cost(world, ident):
    return STAFF[ident][2] * (2 if world["staff"].get(ident) else 1)      # abwerben kostet doppelt


def hire(world, player, ident):
    need(world, player, 2)
    if world["staff"].get(ident) == player["name"]:
        raise e.RuleError("employed")
    if role(world, player, STAFF[ident][0]):
        raise e.RuleError("role_filled")
    cost = hire_cost(world, ident)
    if player["actions"] < 1:
        raise e.RuleError("no_actions")
    e.pay(player, cost)
    e.act(player, 1)
    old = world["staff"].get(ident)
    if old in world["players"]:
        e.note(world["players"][old], "poached", who=STAFF[ident][1], rival=player["name"])
    world["staff"][ident] = player["name"]
    e.log(world, "hired", player["name"], who=STAFF[ident][1])


def fire(world, player, ident):
    if world["staff"].get(ident) != player["name"]:
        raise e.RuleError("not_employed")
    del world["staff"][ident]


# ---------------------------------------------------------------- Vertraege

def new_offers(world):
    r = e.rng(world, "offers")
    for _ in range(3 - len(world["offers"])):
        barrels = r.randrange(2, 16) * 500
        weeks = r.randrange(3, 9)
        price = round(world["price"] * r.uniform(1.05, 1.3), 2)
        world["seq"] += 1
        world["offers"].append({"no": world["seq"], "buyer": r.choice(BUYERS), "barrels": barrels, "price": price,
                                "due": world["day"] + weeks, "penalty": int(barrels * price * 0.25)})


def accept(world, player, no):
    need(world, player, 2)
    offer = next((o for o in world["offers"] if o["no"] == no), None)
    if not offer:
        raise e.RuleError("gone")
    if len(player["contracts"]) >= 3:
        raise e.RuleError("contracts_full")
    e.act(player, 1)
    world["offers"].remove(offer)
    player["contracts"].append(dict(offer, done=0))
    e.log(world, "contract", player["name"], buyer=offer["buyer"], barrels=offer["barrels"])


def deliver(world, player, index):
    contract = player["contracts"][index]
    amount = min(player["oil"], contract["barrels"] - contract["done"])
    if amount < 1:
        raise e.RuleError("amount")
    e.act(player, 1)
    player["oil"] -= amount
    contract["done"] += amount
    money = int(amount * (contract["price"] - freight(player)))
    player["cash"] += money
    if contract["done"] >= contract["barrels"]:
        player["contracts"].remove(contract)
        e.note(player, "contract_done", buyer=contract["buyer"])
    return money


# ---------------------------------------------------------------- Transport

def transport(player):
    if player["pipeline"] == "ok":
        return "pipeline"
    return "rail" if player["rail"] else "truck"


def freight(player):
    return FREIGHT[transport(player)]


def build_rail(world, player):
    need(world, player, 2)
    if player["rail"]:
        raise e.RuleError("building")
    if player["actions"] < 1:
        raise e.RuleError("no_actions")
    e.pay(player, RAIL_COST)
    e.act(player, 1)
    player["rail"] = True


def build_pipeline(world, player):
    need(world, player, 3)
    if player["pipeline"]:
        raise e.RuleError("building")
    if player["actions"] < 2:
        raise e.RuleError("no_actions")
    e.pay(player, PIPE_COST)
    e.act(player, 2)
    player["pipeline"] = world["day"] + PIPE_DAYS
    e.log(world, "pipeline", player["name"])


def repair_pipeline(world, player):
    if player["pipeline"] != "broken":
        raise e.RuleError("not_broken")
    if player["actions"] < 1:
        raise e.RuleError("no_actions")
    e.pay(player, 20000)
    e.act(player, 1)
    player["pipeline"] = "ok"


# ---------------------------------------------------------------- Boerse

def future(world, player, barrels, rising):
    """Wette auf den Preis in 5 Wochen; 20 Prozent Sicherheit."""
    need(world, player, 3)
    if barrels < 1000 or barrels > 20000:
        raise e.RuleError("future_size")
    if len(player["futures"]) >= 3:
        raise e.RuleError("contracts_full")
    margin = int(barrels * world["price"] * 0.2)
    if player["actions"] < 1:
        raise e.RuleError("no_actions")
    e.pay(player, margin)
    e.act(player, 1)
    player["futures"].append({"barrels": barrels, "rising": rising, "at": world["price"],
                              "margin": margin, "due": world["day"] + 5})


def settle(world, player):
    for f in [f for f in player["futures"] if f["due"] <= world["day"]]:
        gain = int((world["price"] - f["at"]) * f["barrels"] * (1 if f["rising"] else -1))
        gain = max(gain, -f["margin"])                      # mehr als die Sicherheit geht nicht verloren
        player["cash"] += f["margin"] + gain
        player["futures"].remove(f)
        e.note(player, "future_won" if gain >= 0 else "future_lost", cost=abs(gain))


# ---------------------------------------------------------------- Politik und Schatten

def donate(world, player):
    need(world, player, 3)
    if player["influence"] >= 3:
        raise e.RuleError("influence_max")
    if player["actions"] < 2:
        raise e.RuleError("no_actions")
    e.pay(player, 30000)
    e.act(player, 2)
    player["influence"] += 1
    e.log(world, "donation", player["name"])


def check_target(world, player, victim):
    other = world["players"].get(victim)
    if not other or other is player:
        raise e.RuleError("no_target")
    if world["day"] - other["joined"] < NEWBIE_DAYS:
        raise e.RuleError("newbie")
    if other["hit_day"] == world["day"]:
        raise e.RuleError("already_hit")
    return other


def inspect(world, player, victim):
    """Umweltamt auf einen Rivalen hetzen: seine Pumpen stehen, bis er sie wieder anfahren darf."""
    need(world, player, 3)
    other = check_target(world, player, victim)
    if player["influence"] < 1:
        raise e.RuleError("no_influence")
    if player["actions"] < 2:
        raise e.RuleError("no_actions")
    e.act(player, 2)
    player["influence"] -= 1
    other["hit_day"] = world["day"]
    if role(world, other, "lawyer") and e.rng(world, "insp", victim).random() < 0.6:
        e.note(other, "inspect_fought")
        return False
    other["closed"] = world["day"] + 1
    e.note(other, "inspected")
    e.log(world, "inspection", victim)
    return True


def sabotage(world, player, victim, kind, friendly=False):
    """Gibt (gelungen, erwischt) zurueck. Nie Totalverlust."""
    if friendly:
        raise e.RuleError("friendly")
    need(world, player, 3)
    other = check_target(world, player, victim)
    if (kind == "rig" and not other["rig"]) or (kind == "tank" and other["oil"] < 500) or (
            kind == "pipeline" and other["pipeline"] != "ok"):
        raise e.RuleError("nothing_there")
    cost, chance = SABOTAGE[kind]
    if player["actions"] < 3:
        raise e.RuleError("no_actions")
    e.pay(player, cost)
    e.act(player, 3)
    other["hit_day"] = world["day"]
    r = e.rng(world, "sabotage", player["name"], victim)
    guarded = role(world, other, "security")
    success = r.random() < chance * (0.4 if guarded else 1.0)
    caught = r.random() < (0.55 if guarded else 0.3)
    if success:
        if kind == "rig":
            other["rig"]["trouble"] = "stuck"
        elif kind == "tank":
            other["oil"] -= other["oil"] * 3 // 10
        else:
            other["pipeline"] = "broken"
        e.note(other, "sabotage_" + kind)
        e.log(world, "sabotage", victim, what=kind)
    if caught:
        fine = 60000 // (2 if role(world, player, "lawyer") else 1)
        player["cash"] -= fine
        player["influence"] = 0
        e.note(player, "caught", cost=fine)
        e.note(other, "culprit", rival=player["name"])
        e.log(world, "scandal", player["name"], victim=victim)
    return success, caught


# ---------------------------------------------------------------- Nacht

def world_events(world):
    r = e.rng(world, "world")
    roll = r.random()
    if roll < 0.04:
        world["price"] = min(55.0, world["price"] + 9)
        e.log(world, "crisis", "")
    elif roll < 0.07:
        world["price"] = max(18.0, world["price"] - 7)
        e.log(world, "glut", "")
    elif roll < 0.12:
        world["storm"] = world["day"]
        e.log(world, "storm", "")
    elif roll < 0.15:
        e.log(world, "strike", "")
        for p in world["players"].values():
            p["cash"] -= 2000 * len(p["wells"])
            if p["wells"]:
                e.note(p, "strike", cost=2000 * len(p["wells"]))


def night(world, player):
    """Alles, was je Firma ueber Nacht geschieht (vor den Fixkosten)."""
    if player["pipeline"] not in ("", "ok", "broken") and world["day"] >= player["pipeline"]:
        player["pipeline"] = "ok"
        e.note(player, "pipeline_done")
    settle(world, player)
    for c in [c for c in player["contracts"] if c["due"] <= world["day"]]:
        fine = c["penalty"] * (c["barrels"] - c["done"]) // c["barrels"]
        if role(world, player, "lawyer"):
            fine //= 2
        player["cash"] -= fine
        player["contracts"].remove(c)
        e.note(player, "penalty", buyer=c["buyer"], cost=fine)
        e.log(world, "default", player["name"], buyer=c["buyer"])
    for ident, owner in list(world["staff"].items()):
        if owner != player["name"]:
            continue
        wage = STAFF[ident][3]
        if player["cash"] >= wage:
            player["cash"] -= wage
        else:
            del world["staff"][ident]
            e.note(player, "quit", who=STAFF[ident][1])
    if player["influence"] and world["day"] % 14 == 0:
        player["influence"] -= 1
