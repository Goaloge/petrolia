#!/usr/bin/env python3
"""Petrolia aus jeder BBS starten, egal in welchem Arbeitsordner:  python3 petrolia_door.py --dropfile ..."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from petrolia.door.__main__ import main

main()
