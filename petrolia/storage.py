"""Eine SQLite-Datei je BBS. Jede Handlung ist eine Transaktion; faellige Tageswechsel werden nachgeholt."""
import datetime
import json
import random
import sqlite3
from contextlib import contextmanager

from . import bots, company, engine


class Store:
    def __init__(self, path, reset_hour=4, clock=datetime.datetime.now, seed=None):
        self.reset_hour, self.clock, self.seed = reset_hour, clock, seed
        self.db = sqlite3.connect(str(path), timeout=15, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS world (id INTEGER PRIMARY KEY, day_date TEXT, data TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS users (key TEXT PRIMARY KEY, player TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS hall (season INTEGER, place INTEGER, name TEXT, worth INTEGER)")

    def close(self):
        self.db.close()

    def _new(self):
        world = engine.new_world(self.seed if self.seed is not None else random.SystemRandom().randrange(1, 10 ** 9))
        bots.join(world)
        company.new_offers(world)
        return world

    @contextmanager
    def turn(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            today = (self.clock() - datetime.timedelta(hours=self.reset_hour)).date()
            row = self.db.execute("SELECT day_date, data FROM world WHERE id = 1").fetchone()
            if row is None:
                world, day = self._new(), today
            else:
                world, day = engine.upgrade(json.loads(row[1])), datetime.date.fromisoformat(row[0])
                bots.join(world)
            passed = (today - day).days
            if passed > 0:
                if engine.over(world):               # die Siegertafel stand einen Tag: neue Saison
                    season = (self.db.execute("SELECT MAX(season) FROM hall").fetchone()[0] or 0) + 1
                    for place, p in enumerate(engine.ranking(world)[:3], 1):
                        self.db.execute("INSERT INTO hall VALUES (?, ?, ?, ?)",
                                        (season, place, p["name"], engine.worth(world, p)))
                    world = self._new()
                    self.db.execute("DELETE FROM users")
                else:
                    for _ in range(min(passed, engine.SEASON_DAYS)):
                        if engine.over(world):
                            break
                        engine.next_day(world)
                day = today
            yield world
            self.db.execute("REPLACE INTO world VALUES (1, ?, ?)",
                            (day.isoformat(), json.dumps(world, ensure_ascii=False)))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def player_of(self, key):
        row = self.db.execute("SELECT player FROM users WHERE key = ?", (key,)).fetchone()
        return row and row[0]

    def remember(self, key, player):
        self.db.execute("REPLACE INTO users VALUES (?, ?)", (key, player))
