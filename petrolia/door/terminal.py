"""Ein- und Ausgabe: stdin/stdout oder der Socket aus DOOR32.SYS. Intern Unicode."""
import codecs
import os
import select
import socket
import sys
import time

CHARSETS = ("cp437", "cp850", "cp852", "cp866", "utf-8")
# Ersatz fuer Zeichen, die ein Zeichensatz nicht kennt
FALLBACK = {"▓": "#", "▒": ":", "░": ".", "█": "#", "▀": "\"", "▄": "_", "▌": "|", "▐": "|", "■": "*",
            "═": "=", "║": "|", "─": "-", "│": "|", "╟": "|", "╢": "|", "≡": "=", "≈": "~", "∙": ".", "·": ".",
            "•": "*", "«": "<", "»": ">", "–": "-", "„": "\"", "“": "\"", "”": "\"", "’": "'", "…": "...",
            "ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}


def _replace(error):
    text = error.object[error.start:error.end]
    out = []
    for ch in text:
        swap = FALLBACK.get(ch)
        if swap is None:
            swap = "+" if "─" <= ch <= "╿" else "?"
        out.append(swap[0])  # genau ein Zeichen, sonst verrutscht das Bild
    return "".join(out), error.end


codecs.register_error("petrolia", _replace)


ARROWS = {lead + end: name for lead in (b"[", b"O") for end, name in
          ((b"A", "UP"), (b"B", "DOWN"), (b"C", "RIGHT"), (b"D", "LEFT"))}


class Hangup(Exception):
    """Verbindung weg, Leerlauf oder Zeit um."""


class Terminal:
    def __init__(self, socket_handle=-1, minutes=60, idle=300, force_charset=None, input_charset=None):
        self.force, self._charset = force_charset, "cp437"
        self.input = input_charset   # nur wenn die BBS die Ausgabe umsetzt, die Eingabe aber nicht
        self.after_cr = False
        self.queue = None
        self.deadline = time.monotonic() + max(1, minutes) * 60
        self.idle = idle
        self.sock = None
        self.saved = None
        self.pending = b""
        if socket_handle >= 0:
            self.sock = socket.socket(fileno=socket_handle)
        elif os.name != "nt" and sys.stdin.isatty():
            import termios
            import tty
            self.saved = termios.tcgetattr(sys.stdin.fileno())
            tty.setraw(sys.stdin.fileno())

    @property
    def charset(self):
        return self.force or self._charset

    @charset.setter
    def charset(self, value):
        self._charset = value

    def close(self):
        if self.saved:
            import termios
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self.saved)
        if self.sock:
            self.sock.detach()  # Der Socket gehoert der BBS

    def minutes_left(self):
        return max(0, int((self.deadline - time.monotonic()) // 60))

    def write(self, text):
        data = text.encode(self.charset, "petrolia")
        try:
            if self.sock:
                self.sock.sendall(data.replace(b"\xff", b"\xff\xff"))
            else:
                sys.stdout.buffer.write(data)
                sys.stdout.buffer.flush()
        except OSError:
            raise Hangup("write")

    def _read(self, timeout):
        """Rohe Bytes; b'' wenn nichts kam."""
        if not self.sock and os.name == "nt" and not sys.stdin.isatty():
            return self._read_pipe_windows(timeout)
        if not self.sock and os.name == "nt":
            import msvcrt
            end = time.monotonic() + timeout
            while not msvcrt.kbhit():
                if time.monotonic() > end:
                    return b""
                time.sleep(0.02)
            return msvcrt.getch()
        source = self.sock if self.sock else sys.stdin.fileno()
        if not select.select([source], [], [], timeout)[0]:
            return b""
        data = self.sock.recv(256) if self.sock else os.read(source, 256)
        if not data:
            raise Hangup("closed")
        return data

    def _read_pipe_windows(self, timeout):
        """select geht unter Windows nicht mit Pipes: ein Thread liest mit."""
        import queue
        import threading
        if self.queue is None:
            self.queue = queue.Queue()

            def pump():
                while True:
                    data = os.read(sys.stdin.fileno(), 256)
                    self.queue.put(data)
                    if not data:
                        return
            threading.Thread(target=pump, daemon=True).start()
        try:
            data = self.queue.get(timeout=timeout)
        except queue.Empty:
            return b""
        if not data:
            raise Hangup("closed")
        return data

    def _byte(self, timeout):
        if not self.pending:
            self.pending = self._read(timeout)
        byte, self.pending = self.pending[:1], self.pending[1:]
        return byte

    def key(self):
        """Ein Zeichen; Eingabetaste als '\\r', Ruecktaste als '\\b', Pfeile als 'UP' usw., andere Folgen als ''."""
        while True:
            left = self.deadline - time.monotonic()
            if left <= 0:
                raise Hangup("time")
            byte = self._byte(min(self.idle, left))
            if not byte:
                raise Hangup("idle" if left > self.idle else "time")
            if self.sock and byte == b"\xff":  # Telnet-Kommando ueberlesen
                command = self._byte(1)
                if command in (b"\xfb", b"\xfc", b"\xfd", b"\xfe"):
                    self._byte(1)
                elif command == b"\xfa":
                    while self._byte(1) not in (b"\xf0", b""):
                        pass
                continue
            if byte == b"\x1b":
                sequence = b""
                while len(sequence) < 8:
                    part = self._byte(0.05)
                    sequence += part
                    if not part or (len(sequence) == 1 and part not in b"[O") or (len(sequence) > 1 and b"@" <= part <= b"~"):
                        break
                return ARROWS.get(sequence, "")
            after_cr, self.after_cr = self.after_cr, byte == b"\r"
            if byte == b"\x00" or (byte == b"\n" and after_cr):
                continue
            if byte == b"\n":       # manche BBSes reichen die Eingabetaste als LF durch
                return "\r"
            if byte in (b"\x7f", b"\x08"):
                return "\b"
            if byte == b"\r":
                return "\r"
            incoming = self.input or self.charset
            if incoming == "utf-8" and byte[0] >= 0xC0:
                for _ in range(1 if byte[0] < 0xE0 else 2 if byte[0] < 0xF0 else 3):
                    byte += self._byte(0.2)
            ch = byte.decode(incoming, "ignore")
            if ch and ch.isprintable():
                return ch
