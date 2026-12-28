# Installing Petrolia

[Deutsche Fassung](INSTALL.md)

## Requirements

- Python 3.9 or newer, no other packages
- An 80x24 ANSI terminal; CP437 character set (default)
- A BBS that writes `DOOR32.SYS`, `DOOR.SYS` or `DORINFO1.DEF`

**So far only Phosphor BBS has been tested** (macOS, telnet). The notes for other systems follow their documentation but have not been tried there. Feedback is welcome.

## Download

Get the zip (`petro030.zip`) or the whole repository and unpack it to, say, `/opt/petrolia`. Keep the folders `petrolia`, `baudland` (shared door code) and the file `petrolia_door.py` together.

Quick test without a BBS:

```
python3 /opt/petrolia/petrolia_door.py --local Name --lang en
```

The account running the BBS needs write access to `/opt/petrolia/data`. On Windows use `py -3` instead of `python3`.

## Options

| Option | Effect |
|---|---|
| `--dropfile PATH` | the node's drop file |
| `--stdio` | use stdin/stdout even if the drop file names a socket |
| `--lang de` or `en` | fixed language; otherwise each new player chooses |
| `--data FOLDER` | where the save game and settings live |

Without `--stdio`: if `DOOR32.SYS` says comm type 2 with a socket handle, the socket is used, otherwise stdin/stdout.

## Synchronet

SCFG -> External Programs -> Online Programs (Doors) -> pick a section -> add:

| Field | Value |
|---|---|
| Command Line | `python3 /opt/petrolia/petrolia_door.py --dropfile %f --stdio` |
| Native Executable | Yes |
| I/O Method | Standard |
| BBS Drop File Type | DOOR32.SYS |
| Multiple Concurrent Users | Yes |

`%f` is the drop file. On Windows I/O Method "Socket" also works in principle; then omit `--stdio`.

## Mystic BBS

In the menu editor add an item with command **D3** (DOOR32). Data:

```
python3 /opt/petrolia/petrolia_door.py --dropfile %Pdoor32.sys
```

`%P` is the node's temp directory (with trailing slash). On Linux and macOS Mystic redirects stdin/stdout itself; if the screen stays blank there, add `--stdio`.

## ENiGMA 1/2

In your menu file (`menu.hjson` or `*-doors.hjson`):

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

Then link `doorPetrolia` from your door menu.

## Phosphor BBS

```
python3 tools/install_petrolia.py /path/to/BBS/instance
```

Copies the game into the instance and adds it with key P to `config/doors.json`. Language and charset come from the BBS.

## Other systems (WWIV, Talisman, EleBBS ...)

Set it up as a native/32-bit external program and pass the node's drop file:

```
python3 /opt/petrolia/petrolia_door.py --dropfile <path to door32.sys / door.sys / dorinfo1.def>
```

See your BBS documentation for the placeholders. DOS-only systems cannot run Petrolia.

## Settings

Optional `data/petrolia/petrolia.ini`:

```
[game]
language = en      ; fixed for everyone, otherwise per player
sabotage = yes     ; no = peaceful game
```

The save game is `data/petrolia/petrolia.db`. Back it up together with `-wal` while nobody plays. The game day changes at 4 a.m. Several nodes can play at once. Play across several BBSes is planned but not built yet.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| Door exits at once | Run the same command by hand and read the message; check paths and write access |
| Blank screen | Wrong I/O type: add or remove `--stdio` |
| Garbage instead of graphics | The terminal must show CP437 (SyncTERM, NetRunner) |
