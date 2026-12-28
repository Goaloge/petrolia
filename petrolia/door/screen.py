"""Farben und Positionen als ANSI-Zeichenketten."""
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
