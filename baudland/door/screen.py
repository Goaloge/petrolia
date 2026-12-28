"""Bilder (.ans in CP437), ihre Textfelder und die Netzkarte als ANSI-Zeichenketten."""
import json
from pathlib import Path

ART = Path(__file__).resolve().parents[2] / "art" / "out"
W = 80
# Farbnummern wie in ANSI (ab 8 hell)
BLACK, RED, GREEN, BROWN, BLUE, MAGENTA, CYAN, GREY = range(8)
DGREY, LRED, LGREEN, YELLOW, LBLUE, LMAGENTA, LCYAN, WHITE = range(8, 16)


def color(fg, bg=BLACK):
    return "\x1b[0;%s%d;%dm" % ("1;" if fg > 7 else "", 30 + fg % 8, 40 + bg)


def at(x, y, text, fg=GREY, bg=BLACK):
    return "\x1b[%d;%dH%s%s" % (y + 1, x + 1, color(fg, bg), text)


def clean(text):
    """Keine Steuerzeichen aus Namen oder Dateien aufs Terminal lassen."""
    return "".join(ch for ch in str(text) if ch.isprintable())


def fit(text, width, align="left"):
    text = clean(text)[:width]
    return {"left": text.ljust, "right": text.rjust, "center": text.center}[align](width)


class Art:
    def __init__(self, directory=ART):
        self.directory = Path(directory)
        self.cache = {}

    def load(self, name):
        if name not in self.cache:
            picture = (self.directory / (name + ".ans")).read_bytes().decode("cp437")
            slots = json.loads((self.directory / (name + ".slots.json")).read_text(encoding="utf-8"))
            self.cache[name] = picture, {s["key"]: s for s in slots}
        return self.cache[name]

    def render(self, name, values):
        """values: Feldname -> Text. Feldname mit oder ohne Bildnamen davor."""
        picture, slots = self.load(name)
        out = [picture]
        for key, text in values.items():
            slot = slots.get(key) or slots.get("%s.%s" % (name, key))
            if slot and text:
                out.append(at(slot["x"], slot["y"], fit(text, slot["width"], slot["align"]),
                              slot["fg"], slot["bg"]))
        return "".join(out)


def panel(lines, colors=()):
    """Textkasten unter den Bildern selbst fuellen (Zeilen 17 bis 20, linksbuendig)."""
    out = []
    for i in range(4):
        text = lines[i] if i < len(lines) else ""
        out.append(at(3, 17 + i, fit(text, 74), colors[i] if i < len(colors) else GREY))
    return "".join(out)


def prompt(text, fg=LGREEN):
    """Eingabezeile ueber dem Menue; der Cursor bleibt hinter dem Text."""
    text = clean(text)[:76]
    return at(2, 22, " " * 76) + at(2, 22, text, fg)


def menu(text):
    return at(1, 23, " " * 78) + at(2, 23, clean(text)[:76], WHITE)


# Lage der Nachbarn um den eigenen Anschluss (bis zu 5)
PLACES = ((6, 4), (42, 4), (44, 11), (24, 17), (4, 11))
CENTRE = (24, 10)


def netmap(nodes, here, texts):
    """nodes: bis zu 5 Nachbarn als (Nummer, Art, weitere Nummern, Leitung_tot). here: (Nummer, Art).
    texts: title, area, side (Zeilen fuer die rechte Spalte als (Text, Farbe, Hintergrund))."""
    looks = {"unknown": (GREY, BLACK, "?"), "bare": (WHITE, BLUE, "."), "box": (WHITE, GREEN, "$"),
             "office": (WHITE, BROWN, "A"), "you": (WHITE, BROWN, "@"), "own": (WHITE, MAGENTA, "#"),
             "rival": (WHITE, RED, "!")}
    cells = [[(" ", GREY, BLACK)] * W for _ in range(24)]

    def put(x, y, text, fg=GREY, bg=BLACK):
        for i, ch in enumerate(text):
            if 0 <= x + i < W and 0 <= y < 24:
                cells[y][x + i] = (ch, fg, bg)

    for y in range(1, 22):
        for x in range(1, 60, 4):
            if y % 2 == 0:
                put(x, y, "·", BLUE)

    cx, cy = CENTRE[0] + 5, CENTRE[1] + 1
    for (x, y), (_, _, _, dead) in zip(PLACES, nodes):
        nx, ny = x + 5, y + 1
        line = DGREY if dead else LCYAN
        step = 1 if nx >= cx else -1
        if ny != cy:
            for yy in range(min(ny, cy) + 1, max(ny, cy)):
                put(cx, yy, "│" if dead else "║", line)
        if nx != cx:
            for xx in range(cx + step, nx, step):
                put(xx, ny, "-" if dead else "═", line)
            if ny != cy:
                put(cx, ny, ("╔" if step > 0 else "╗") if ny < cy else ("╚" if step > 0 else "╝"), line)

    def node(x, y, number, kind, key):
        fg, bg, mark = looks[kind]
        put(x, y, "▄" * 11, bg if bg else DGREY)
        put(x, y + 1, (" %s %03d" % (mark, number)).ljust(11), fg, bg)
        put(x, y + 2, "▀" * 11, bg if bg else DGREY)
        if key:
            put(x + 7, y + 1, "[%s]" % key, YELLOW if bg == BLACK else WHITE, bg)

    node(*CENTRE, here[0], here[1] if here[1] in ("box", "own", "rival") else "you", "")
    put(CENTRE[0] - 1, CENTRE[1] + 1, "»", YELLOW)
    put(CENTRE[0] + 11, CENTRE[1] + 1, "«", YELLOW)
    for index, ((x, y), (number, kind, beyond, _)) in enumerate(zip(PLACES, nodes)):
        node(x, y, number, kind, str(index + 1))
        if beyond:
            put(x, y + 3, ("» " + " ".join("%03d" % n for n in beyond[:3]))[:16], DGREY)

    put(0, 0, fit("", W), WHITE, BLUE)
    put(0, 0, "▓▒░", CYAN, BLUE)
    put(W - 3, 0, "░▒▓", CYAN, BLUE)
    put(4, 0, clean(texts["title"])[:40], YELLOW, BLUE)
    put(48, 0, fit(texts["area"], 28, "right"), WHITE, BLUE)
    for y in range(1, 22):
        put(61, y, "▐", BLUE)
    for i, (text, fg, bg) in enumerate(texts["side"][:20]):
        put(63, 2 + i, clean(text)[:16], fg, bg)

    out = ["\x1b[0m\x1b[2J"]
    for y in range(22):
        out.append("\x1b[%d;1H" % (y + 1))
        last = None
        for ch, fg, bg in cells[y]:
            if (fg, bg) != last:
                out.append(color(fg, bg))
                last = (fg, bg)
            out.append(ch)
    return "".join(out)
