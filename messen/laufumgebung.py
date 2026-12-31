"""Hält fest, unter welchen Bedingungen ein Lauf gemessen wird, und stoppt bei Änderungen."""

import sys
from dataclasses import asdict, dataclass

import dateien
from messen import ollama_aufruf


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Laufumgebung:
    aufloesung_dpi: int
    zeitlimit_sekunden: int
    ollama_version: str
    # Je Modell und Variante die Anfrage mit Prompt, Schema und Modelleinstellungen
    anfragen: list[dict]


def speichere_umgebung(plan, anfragen):
    """Hält beim ersten Start fest, womit gemessen wird."""
    lauf = Laufumgebung(
        aufloesung_dpi=plan.aufloesung_dpi,
        zeitlimit_sekunden=plan.zeitlimit_sekunden,
        ollama_version=ollama_aufruf.lies_ollama_version(),
        # values liefert die Anfragen ohne ihre Schlüssel, in der Reihenfolge des Plans.
        anfragen=list(anfragen.values()),
    )
    # JSON kennt keine Dataclasses. asdict macht daraus ein Dictionary.
    dateien.speichere_json(dateien.bestimme_umgebungsdatei(plan), asdict(lauf))


def pruefe_versuchsbedingungen(plan, anfragen):
    """Stoppt einen Neustart, wenn der Lauf unter anderen Bedingungen begonnen hat."""
    umgebung = dateien.lade_json(dateien.bestimme_umgebungsdatei(plan))
    geaendert = []
    if umgebung["aufloesung_dpi"] != plan.aufloesung_dpi:
        geaendert.append("Auflösung")
    if umgebung["zeitlimit_sekunden"] != plan.zeitlimit_sekunden:
        geaendert.append("Zeitlimit")
    if umgebung["anfragen"] != list(anfragen.values()):
        geaendert.append("Modelle, Varianten, Prompt, Schema oder Modelleinstellungen")

    if geaendert:
        # join verbindet die Einträge zu einem Text, zum Beispiel "Auflösung, Zeitlimit".
        sys.exit(
            f"Der Lauf {plan.name} hat unter anderen Bedingungen begonnen. "
            f"Geändert: {', '.join(geaendert)}. Gib dem geänderten Plan einen neuen Namen."
        )
