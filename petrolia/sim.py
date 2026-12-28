"""Balance pruefen: ein "Mensch" nach Schema gegen die Computer-Konzerne.  python3 -m petrolia.sim [Laeufe]"""
import sys

from . import bots, company
from . import engine as e


def run(seed):
    world = e.new_world(seed)
    bots.join(world)
    company.new_offers(world)
    p = e.new_player(world, "Sim")
    while not e.over(world):
        bots.turn(world, p, "trader", 4)
        e.next_day(world)
    rivals = [e.worth(world, o) for o in world["players"].values() if o["bot"]]
    return e.worth(world, p), len(p["wells"]), p["lost"], rivals, sum(o["lost"] for o in world["players"].values() if o["bot"])


def main(count):
    results = [run(s) for s in range(count)]
    money = sorted(r[0] for r in results)
    rivals = sorted(x for r in results for x in r[3])
    n = len(money)
    print("Spieler: schlecht %d, Mitte %d, gut %d" % (money[n // 10], money[n // 2], money[n * 9 // 10]))
    print("Konzerne: schlecht %d, Mitte %d, gut %d" % (
        rivals[len(rivals) // 10], rivals[len(rivals) // 2], rivals[len(rivals) * 9 // 10]))
    print("Quellen %.1f, Pleiten Spieler %d%%, Pleiten je Konzern %.2f" % (
        sum(r[1] for r in results) / n, 100 * sum(1 for r in results if r[2]) // n,
        sum(r[4] for r in results) / n / len(bots.ROSTER)))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
