"""Legt fest, was getestet wird.

Für einen neuen Versuch einen Plan kopieren, umbenennen und in waehle_plan eintragen.
"""

from dataclasses import dataclass
from pathlib import Path

import dateien


def waehle_plan():
    """Gibt den Plan für den nächsten Versuch zurück."""
    return vergleich01


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Versuchsplan:
    name: str
    # Bei None liegen die Messungen in laeufe/<name>.
    # Nur archiv900 verweist auf den Ordner der ersten Versuchsreihe.
    messordner: Path | None
    # "G" nimmt Prompt und Schema aus G. "F_mit_B" nimmt den Prompt aus F und das Schema aus B.
    varianten: list[str]
    modelle: list[str]
    # "synthetisch" nutzt den bisherigen Bestand. Andere Batches liegen in eingaben/<batch>.
    batch: str
    # None wählt alle PDFs aus. Sonst stehen hier Dateinamen ohne Endung,
    # beim Batch "synthetisch" die Nummern (4 für SYN-04).
    belege: list[int] | list[str] | None
    aufloesung_dpi: int
    zeitlimit_sekunden: int
    wartezeit_sekunden: int


# range zählt von 1 bis 20, denn die obere Grenze gehört nicht dazu. list macht daraus eine Liste.
ALLE_BELEGE = list(range(1, 21))

# prompt und schemaverwaltung ist ganz gut. kann man das optimieren? wieso brauchen wir ein schema und ein template?
# Die drei besten Varianten der ersten Versuchsreihe im direkten Vergleich
vergleich01 = Versuchsplan(
    name="vergleich01",
    messordner=None,
    varianten=["G", "I", "F"],
    modelle=["qwen3.5"],
    batch="synthetisch",
    belege=[4, 11, 20],
    aufloesung_dpi=170,
    zeitlimit_sekunden=900,
    wartezeit_sekunden=30,
)

# Liegt es am Prompt oder am Schema?
kreuz01 = Versuchsplan(
    name="kreuz01",
    messordner=None,
    varianten=["B", "F", "B_mit_F", "F_mit_B"],
    modelle=["qwen3.5", "nuextract3"],
    batch="synthetisch",
    belege=ALLE_BELEGE,
    aufloesung_dpi=170,
    zeitlimit_sekunden=900,
    wartezeit_sekunden=30,
)

# Eine einzige Messung, um zu sehen, ob alles läuft
funktionstest = Versuchsplan(
    name="funktionstest",
    messordner=None,
    varianten=["G"],
    modelle=["qwen3.5"],
    batch="synthetisch",
    belege=[1],
    aufloesung_dpi=170,
    zeitlimit_sekunden=900,
    wartezeit_sekunden=30,
)

# Die 900 Messungen der ersten Versuchsreihe. Sie sind vollständig und werden nur ausgewertet.
archiv900 = Versuchsplan(
    name="archiv900",
    messordner=dateien.ARCHIV,
    varianten=["A", "B", "C", "D", "E", "F", "G", "H", "I"],
    modelle=["qwen3.5", "nuextract3", "gemma4", "granite-vision", "ministral3"],
    batch="synthetisch",
    belege=ALLE_BELEGE,
    aufloesung_dpi=170,
    zeitlimit_sekunden=900,
    wartezeit_sekunden=30,
)
