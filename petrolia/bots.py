"""Computer-Konzerne. Sie spielen mit denselben Regeln wie Menschen, je einen Zug pro Nacht."""
from . import company
from . import engine as e

# Name: (Art, so viele Quellen wollen sie hoechstens)
ROSTER = {"Krupski Oil": ("cautious", 2), "Lone Star AG": ("bold", 3), "Baronin Falk": ("trader", 3),
          "Schwarz & Co": ("shady", 2)}


def join(world):
    for name, (kind, _) in ROSTER.items():
        if name not in world["players"]:
            e.new_player(world, name)["bot"] = kind


def tried(action, *args):
    try:
        action(*args)
        return True
    except e.RuleError:
        return False


def play(world):
    for player in [p for p in world["players"].values() if p["bot"]]:
        turn(world, player, *ROSTER.get(player["name"], ("cautious", 2)))


def turn(world, p, kind, wanted):
    stock = p["stock"]
    for i, c in reversed(list(enumerate(p["contracts"]))):
        if p["oil"] >= min(c["barrels"] - c["done"], 1000):
            tried(company.deliver, world, p, i)
    if p["oil"] and not p["contracts"]:
        tried(e.sell, world, p, p["oil"])
    for i, well in enumerate(p["wells"]):
        if well["broken"]:
            if not stock["spare"]:
                tried(e.order, world, p, "spare", 2, True)
            tried(e.repair, world, p, i)
    if p["pipeline"] == "broken":
        tried(company.repair_pipeline, world, p)
    rig = p["rig"]
    if rig and rig["trouble"] and not tried(e.secure, world, p):
        if kind == "bold":
            tried(e.push_on, world, p)
        else:
            tried(e.order, world, p, "mud", 3, True)
            tried(e.secure, world, p)
    rig = p["rig"]
    if rig and rig["found"]:
        for item, n in zip(("cement", "pump"), e.completion(rig["parcel"])):
            if stock[item] < n:
                tried(e.order, world, p, item, n - stock[item], True)
        tried(e.complete, world, p)
    if not p["rig"] and len(p["wells"]) < wanted and world["day"] % 3 == 0:
        prospect(world, p)
    if p["rig"]:
        for item, want in (("pipe", 3), ("casing", 3), ("mud", 5), ("bit", 1)):
            have = stock[item] + p["orders"].get(item, 0)
            if have < want:
                tried(e.order, world, p, item, want - have, False)
    if p["cash"] < 30000:
        tried(e.borrow, p, 40000)
    if p["cash"] > 200000 and p["debt"]:
        tried(e.repay, p, min(p["debt"], p["cash"] - 150000))
    extras(world, p, kind)


def prospect(world, p):
    open_land = [i for region in e.REGIONS if region[0] != "nordsee" and region[4] <= p["stage"]
                 for i in range(region[2], region[2] + region[3])]
    free = [i for i in open_land if not world["parcels"][i]["drilled"] and world["parcels"][i]["owner"] in (None, p["name"])
            and world["parcels"][i]["price"] <= p["cash"] // 4]
    r = e.rng(world, "bot", p["name"])
    r.shuffle(free)
    for i in free[:3]:
        if str(i) not in p["surveys"] and not tried(e.survey, world, p, i, "seismic"):
            return
        if p["surveys"][str(i)]["oil"]:
            if world["parcels"][i]["owner"] is None and not tried(e.buy_parcel, world, p, i):
                return
            tried(e.start_drilling, world, p, i)
            return


def extras(world, p, kind):
    r = e.rng(world, "botx", p["name"])
    if p["stage"] >= 2 and p["cash"] > 120000:
        if not p["rail"]:
            tried(company.build_rail, world, p)
        wish = {"cautious": "d2", "bold": "d1", "trader": "t1", "shady": "s2"}[kind]
        if not world["staff"].get(wish) and r.random() < 0.2:
            tried(company.hire, world, p, wish)
        if kind == "trader" and world["offers"] and not p["contracts"]:
            offer = world["offers"][0]
            if offer["barrels"] <= p["oil"] + sum(e.rate(w) for w in p["wells"]) * (offer["due"] - world["day"]) // 2:
                tried(company.accept, world, p, offer["no"])
    if kind == "shady" and p["stage"] >= 3 and p["cash"] > 150000 and r.random() < 0.12:
        targets = [o for o in world["players"].values() if o is not p and (o["rig"] or o["oil"] > 2000)]
        if targets:
            other = max(targets, key=lambda o: e.worth(world, o))
            tried(company.sabotage, world, p, other["name"], "rig" if other["rig"] else "tank")
