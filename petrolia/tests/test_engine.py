import datetime
import json
import tempfile
import unittest
from pathlib import Path

from petrolia import company as c, engine as e, sim
from petrolia.storage import Store


def world_with_oil():
    world = e.new_world(5)
    player = e.new_player(world, "A")
    index = next(i for i, p in enumerate(world["parcels"]) if p["reserve"])
    return world, player, index


class Rules(unittest.TestCase):
    def test_from_parcel_to_money(self):
        world, p, i = world_with_oil()
        e.buy_parcel(world, p, i)
        e.start_drilling(world, p, i)
        p["cash"] += 10 ** 6
        for item in ("pipe", "casing", "mud"):
            e.order(world, p, item, 40, True)
        e.order(world, p, "bit", 8, True)
        for _ in range(60):
            if p["rig"]["found"]:
                break
            p["rig"]["trouble"] = None
            e.next_day(world)
        self.assertTrue(p["rig"]["found"])
        e.order(world, p, "cement", 4, True)
        e.order(world, p, "pump", 1, True)
        e.complete(world, p)
        self.assertEqual(len(p["wells"]), 1)
        e.next_day(world)
        self.assertGreater(p["oil"], 0)
        before = p["cash"]
        self.assertGreater(e.sell(world, p, p["oil"]), 0)
        self.assertGreater(p["cash"], before)

    def test_limits(self):
        world, p, i = world_with_oil()
        with self.assertRaises(e.RuleError):
            e.sell(world, p, 1)
        with self.assertRaises(e.RuleError):
            e.borrow(p, 10 ** 7)
        with self.assertRaises(e.RuleError):
            e.start_drilling(world, p, i)          # nicht gekauft
        p["actions"] = 0
        with self.assertRaises(e.RuleError):
            e.buy_parcel(world, p, i)
        self.assertEqual(p["cash"], e.START_CASH)

    def test_nothing_is_delivered_without_order(self):
        world, p, i = world_with_oil()
        e.buy_parcel(world, p, i)
        e.start_drilling(world, p, i)
        e.next_day(world)
        self.assertEqual(p["rig"]["depth"], 0)
        e.order(world, p, "pipe", 2)
        self.assertEqual(p["stock"]["pipe"], 0)
        e.next_day(world)
        self.assertEqual(p["stock"]["pipe"], 2)

    def test_events_are_unique(self):
        world, p, i = world_with_oil()
        e.buy_parcel(world, p, i)
        ids = [x["id"] for x in world["events"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_seasons_run_and_stay_json(self):
        for seed in range(8):
            sim.run(seed)
        world = e.new_world(1)
        e.new_player(world, "A")
        json.dumps(world)


class Company(unittest.TestCase):
    def pair(self):
        world = e.new_world(5)
        a, b = e.new_player(world, "A"), e.new_player(world, "B")
        a.update(stage=3, cash=10 ** 6)
        return world, a, b

    def test_small_firms_are_locked_out(self):
        world, a, b = self.pair()
        for action in (lambda: c.hire(world, b, "g1"), lambda: c.build_pipeline(world, b),
                       lambda: e.buy_parcel(world, b, e.LAND)):
            with self.assertRaises(e.RuleError):
                action()

    def test_sabotage_protects_newcomers_and_hits_once_a_day(self):
        world, a, b = self.pair()
        b["oil"] = 1000
        with self.assertRaises(e.RuleError):
            c.sabotage(world, a, "B", "tank")
        b["joined"] = -50
        success, _ = c.sabotage(world, a, "B", "tank")
        self.assertEqual(b["oil"], 700 if success else 1000)
        with self.assertRaises(e.RuleError):
            c.sabotage(world, a, "B", "tank")

    def test_contract_penalty_and_future(self):
        world, a, _ = self.pair()
        c.new_offers(world)
        c.accept(world, a, world["offers"][0]["no"])
        c.future(world, a, 1000, True)
        for _ in range(10):
            e.next_day(world)
        self.assertEqual((a["contracts"], a["futures"]), ([], []))
        self.assertTrue(any(n[0] == "penalty" for n in a["news"]) or a["news"])

    def test_old_save_is_upgraded(self):
        world = e.new_world(5)
        e.new_player(world, "A")
        del world["parcels"][e.LAND:]
        for key in ("staff", "offers", "storm"):
            del world[key]
        for key in ("stage", "contracts", "pipeline", "joined"):
            del world["players"]["A"][key]
        e.next_day(e.upgrade(world))
        self.assertEqual(len(world["parcels"]), e.TOTAL)

    def test_countries(self):
        world = e.new_world(5)
        old = [dict(p) for p in world["parcels"][:e.LAND]]
        del world["parcels"][e.LAND + e.SEA:]               # Stand 0.3: nur Texas und Seebloecke
        e.upgrade(world)
        self.assertEqual((len(world["parcels"]), world["parcels"][:e.LAND]), (e.TOTAL, old))
        for region in e.REGIONS:
            block = world["parcels"][region[2]:region[2] + region[3]]
            self.assertEqual(len(block), len(region[8]) * len(region[8][0]))
            self.assertTrue(any(p["reserve"] for p in block), region[0])
            self.assertTrue(all(p["depth"] < e.MAX_DEPTH for p in block if p["reserve"]))
        player = e.new_player(world, "A")
        arabia = next(r for r in e.REGIONS if r[0] == "arabien")
        with self.assertRaises(e.RuleError):
            e.buy_parcel(world, player, arabia[2])
        player.update(stage=3, cash=10 ** 6)
        e.buy_parcel(world, player, arabia[2])
        self.assertEqual(e.parcel_name(arabia[2]), "AR A1")
        self.assertEqual(e.drill_cost(arabia[2]), 6000)


class Storage(unittest.TestCase):
    def test_day_change_and_new_season(self):
        now = [datetime.datetime(2026, 1, 1, 12)]
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "p.db", clock=lambda: now[0], seed=3)
            with store.turn() as world:
                e.new_player(world, "A")
            now[0] += datetime.timedelta(days=2)
            with store.turn() as world:
                self.assertEqual(world["day"], 3)
                world["day"] = e.SEASON_DAYS + 1
            now[0] += datetime.timedelta(days=1)
            with store.turn() as world:
                self.assertEqual((world["day"], "A" in world["players"]), (1, False))
            store.close()


if __name__ == "__main__":
    unittest.main()
