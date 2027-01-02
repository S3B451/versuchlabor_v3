"""Legt fest, was getestet wird.

Für einen neuen Versuch einen Plan kopieren, umbenennen und in waehle_plan eintragen.
"""

from dataclasses import dataclass


def waehle_plan():
    """Gibt den Plan für den nächsten Versuch zurück."""
    return vergleich01


# @dataclass erzeugt unter anderem die Methode, die beim Anlegen des Plans die Felder setzt.
@dataclass
class Versuchsplan:
    # Der Name bestimmt die Ordner laeufe/<name> und ergebnisse/<name>.
    name: str
    # "G" nimmt Prompt und Schema aus G. "F_mit_B" nimmt den Prompt aus F und das Schema aus B.
    varianten: list[str]
    modelle: list[str]
    # "synthetisch" nutzt den bisherigen Bestand. Andere Batches liegen in eingaben/<batch>.
    batch: str
    # None wählt beim ersten Start alle PDFs aus. Danach gilt die gespeicherte Auswahl.
    # Eine Liste enthält Dateinamen ohne Endung, bei "synthetisch" Nummern (4 für SYN-04).
    belege: list[int] | list[str] | None
    aufloesung_dpi: int
    zeitlimit_sekunden: int


# range zählt von 1 bis 20, denn die obere Grenze gehört nicht dazu. list macht daraus eine Liste.
ALLE_BELEGE = list(range(1, 21))

# Lässt sich die Verwaltung von Prompts und Schemata vereinfachen?
# Warum braucht NuExtract neben dem Schema auch eine Vorlage?

# Die drei besten Varianten der ersten Versuchsreihe im direkten Vergleich
vergleich01 = Versuchsplan(
    name="vergleich01",
    varianten=["G", "I", "F"],
    modelle=["qwen3.5"],
    batch="synthetisch",
    belege=[4, 11, 20],
    aufloesung_dpi=170,
    zeitlimit_sekunden=900,
)

# Liegt es am Prompt oder am Schema?
kreuz01 = Versuchsplan(
    name="kreuz01",
    varianten=["B", "F", "B_mit_F", "F_mit_B"],
    modelle=["qwen3.5", "nuextract3"],
    batch="synthetisch",
    belege=ALLE_BELEGE,
    aufloesung_dpi=170,
    zeitlimit_sekunden=900,
)

# Eine einzige Messung, um zu sehen, ob alles läuft
funktionstest = Versuchsplan(
    name="funktionstest",
    varianten=["G"],
    modelle=["qwen3.5"],
    batch="synthetisch",
    belege=[1],
    aufloesung_dpi=170,
    zeitlimit_sekunden=900,
)
