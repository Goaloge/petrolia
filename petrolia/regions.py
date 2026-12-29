"""Die Foerderlaender. Jedes Land ist ein Stueck der Parzellenliste; Texas ist die alte Karte (0..47), die
Nordsee sind die alten Seebloecke (48..55), alles Weitere haengt dahinter. Das Gelaenderaster steuert Regeln und Bild.

Gelaende: . eben  w Wasser nah  d Wueste  m Gebirge  s Sumpf  f Dschungel  t Tundra  ~ See"""

REGIONS = (
    # Kennung, Vorsilbe, erster Block, Anzahl, ab Stufe, Preisfaktor, Vorratsfaktor, Tiefenaufschlag, Gelaende
    ("texas", "", 0, 48, 1, 1.0, 1.0, 0, ("........", ".dd.....", ".ddd..w.", "..d..ww.", ".....w..", "....ww..")),
    ("nordsee", "", 48, 8, 3, 1.0, 1.0, 0, ("~~~~", "~~~~")),
    ("venezuela", "VE ", 56, 48, 2, 2.0, 1.5, 0, ("wwwwwwww", "..www...", "ff..ff.m", "fffw..mm", "ffwffmmm", "fwffffmm")),
    ("nigeria", "NG ", 104, 48, 2, 2.0, 1.6, 0, ("......ff", ".w..ffff", ".ww.ffff", "s.wwfsff", "ssswsssf", "wwwwwwww")),
    ("arabien", "AR ", 152, 48, 3, 3.5, 2.5, 0, ("ddddddmm", "ddwwdddm", "ddwwdddd", "dddddddd", "wwdddddd", "wwwddddd")),
    ("sibirien", "SI ", 200, 48, 3, 2.0, 2.2, 200, ("tttttmmm", "ttwtttmm", "tttwtttt", "sstttwtt", "sssttttw", "tsstttww")),
)
TOTAL = 248
# Gelaende: (Mehrkosten beim Bohrbeginn, Risikofaktor, Tiefenaufschlag)
TERRAIN = {".": (0, 1.0, 0), "w": (-2000, 1.0, 0), "d": (3000, 1.0, 0), "m": (0, 1.15, 300), "s": (1000, 1.4, 0),
           "f": (1500, 1.1, 0), "t": (2000, 1.0, 0), "~": (0, 1.3, 0)}


def region_of(index):
    return next(r for r in REGIONS if r[2] <= index < r[2] + r[3])


def terrain_of(index):
    r = region_of(index)
    row, col = divmod(index - r[2], len(r[8][0]))
    return r[8][row][col]
