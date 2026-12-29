# Petrolia

An oil tycoon door game for bulletin board systems. · Ein Öl-Wirtschaftsspiel als BBS-Door.

![Title](docs/01_titel.png)

It is 1980. You own a used drilling rig and a loan. Survey land, buy material, drill, pump, store and sell, sign contracts, hire experts, speculate, bribe, sabotage - and go offshore. Since 0.4.0 a world map offers six oil countries, each with its own terrain. One real day is one game week; a season lasts 84 days.

- ANSI graphics, CP437 or UTF-8, 80x24
- English and German, manual built into the game
- Four computer companies, several human players and nodes
- DOOR32.SYS, DOOR.SYS, DORINFO1.DEF; stdio or socket
- Python 3.9+, standard library only

![World map](docs/05_world.png)
![Arabia](docs/06_arabia.png)
![Platform](docs/19_plattform.png)
![Staff](docs/04_personal.png)

## Install

[Installation (English)](petrolia/INSTALL.en.md) · [Installation (Deutsch)](petrolia/INSTALL.md) · or get the zip from [Releases](../../releases).

```
python3 petrolia_door.py --local YourName
```

## Status

Version 0.4.4. Tested with Phosphor BBS on macOS only; notes for other BBS software are untested, and balance has not yet seen a full season with real players. Play across several BBSes is planned, not built. Bug reports are welcome.

## Develop

```
python3 -m unittest discover -s petrolia/tests -t .
python3 -m petrolia.sim 100
python3 tools/release.py
```

MIT License.
