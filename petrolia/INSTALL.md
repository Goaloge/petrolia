# Petrolia installieren

[English version](INSTALL.en.md)

## Voraussetzungen

- Python 3.9 oder neuer, keine weiteren Pakete
- Terminal 80×24 mit ANSI; Zeichensatz CP437 (Vorgabe)
- Die BBS schreibt `DOOR32.SYS`, `DOOR.SYS` oder `DORINFO1.DEF`

**Erprobt ist bisher nur Phosphor BBS** (macOS, über Telnet). Die Anleitungen für die anderen Systeme folgen deren Dokumentation, wurden aber dort noch nicht ausprobiert. Rückmeldungen sind willkommen.

## Herunterladen

Das Zip (`petro030.zip`) oder das ganze Repository holen und zum Beispiel nach `/opt/petrolia` entpacken. Die Ordner `petrolia`, `baudland` (gemeinsame Door-Bausteine) und die Datei `petrolia_door.py` müssen zusammen bleiben.

Kurzer Test ohne BBS:

```
python3 /opt/petrolia/petrolia_door.py --local Name --lang de
```

Der Benutzer, unter dem die BBS läuft, braucht Schreibrecht auf `/opt/petrolia/data`. Unter Windows statt `python3` meist `py -3`.

## Optionen

| Option | Wirkung |
|---|---|
| `--dropfile PFAD` | Dropfile des Nodes |
| `--stdio` | Ein-/Ausgabe über stdin/stdout, auch wenn das Dropfile einen Socket nennt |
| `--lang de` oder `en` | Sprache fest; ohne Angabe wählt jeder neue Spieler selbst |
| `--data ORDNER` | Ablage für Spielstand und Einstellungen |

Ohne `--stdio` gilt: Steht in `DOOR32.SYS` Verbindungsart 2 mit einem Socket-Handle, wird der Socket benutzt, sonst stdin/stdout.

## Synchronet

SCFG → External Programs → Online Programs (Doors) → Abschnitt wählen → neuer Eintrag:

| Feld | Wert |
|---|---|
| Command Line | `python3 /opt/petrolia/petrolia_door.py --dropfile %f --stdio` |
| Native Executable | Yes |
| I/O Method | Standard |
| BBS Drop File Type | DOOR32.SYS |
| Multiple Concurrent Users | Yes |

`%f` steht für das geschriebene Dropfile. Unter Windows ist auch I/O Method „Socket“ möglich, dann `--stdio` weglassen.

## Mystic BBS

Im Menü-Editor einen Eintrag mit dem Befehl **D3** (DOOR32) anlegen. Feld „Data“:

```
python3 /opt/petrolia/petrolia_door.py --dropfile %Pdoor32.sys
```

`%P` ist das Temp-Verzeichnis des Nodes (mit Schrägstrich am Ende). Unter Linux und macOS leitet Mystic stdin/stdout selbst um; bleibt der Bildschirm dort leer, `--stdio` anhängen.

## ENiGMA½

In der Menüdatei (`menu.hjson` bzw. `*-doors.hjson`):

```
doorPetrolia: {
    desc: Petrolia
    module: abracadabra
    config: {
        name: Petrolia
        dropFileType: DOOR32
        cmd: python3
        args: [ "/opt/petrolia/petrolia_door.py", "--dropfile", "{dropFilePath}", "--stdio" ]
        io: stdio
    }
}
```

Dann im Door-Menü auf `doorPetrolia` verweisen.

## Phosphor BBS

```
python3 tools/install_petrolia.py /pfad/zur/BBS/instance
```

Kopiert das Spiel in die Instanz und trägt es mit der Taste P in `config/doors.json` ein. Sprache und Zeichensatz kommen aus der BBS.

## Andere Systeme (WWIV, Talisman, EleBBS …)

Als externes 32-Bit- bzw. natives Programm einrichten und den Pfad zum Dropfile des Nodes übergeben:

```
python3 /opt/petrolia/petrolia_door.py --dropfile <Pfad zum door32.sys / door.sys / dorinfo1.def>
```

Die Platzhalter für den Pfad stehen in der Doku deiner BBS. DOS-basierte Systeme ohne native Programme können Petrolia nicht starten.

## Einstellungen

Optional `data/petrolia/petrolia.ini`:

```
[game]
language = de      ; fest für alle, sonst Wahl je Spieler
sabotage = yes     ; no = friedliches Spiel
```

Der Spielstand liegt in `data/petrolia/petrolia.db`. Zum Sichern diese Datei samt `-wal` kopieren, wenn niemand spielt. Der Spieltag wechselt um 4 Uhr. Mehrere Nodes können gleichzeitig spielen. Ein Verbund über mehrere BBSes ist geplant, aber noch nicht gebaut.

## Wenn etwas nicht geht

| Problem | Ursache und Abhilfe |
|---|---|
| Door endet sofort | Von Hand mit demselben Befehl starten und die Meldung lesen; Pfade und Schreibrecht prüfen |
| Bildschirm bleibt leer | I/O-Art passt nicht: `--stdio` hinzufügen oder weglassen |
| Zeichensalat statt Grafik | Das Terminal muss CP437 anzeigen (SyncTERM, NetRunner) |
