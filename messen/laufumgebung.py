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
    # Unter "qwen3.5/G" steht die Anfrage mit Prompt, Schema und Modelleinstellungen.
    anfragen: dict


def speichere_umgebung(plan, anfragen):
    """Hält beim ersten Start fest, womit gemessen wird."""
    lauf = Laufumgebung(
        aufloesung_dpi=plan.aufloesung_dpi,
        zeitlimit_sekunden=plan.zeitlimit_sekunden,
        ollama_version=ollama_aufruf.lies_ollama_version(),
        anfragen=anfragen,
    )
    # JSON kennt keine Dataclasses. asdict macht daraus ein Dictionary.
    dateien.speichere_json(dateien.bestimme_umgebungsdatei(plan), asdict(lauf))


def pruefe_versuchsbedingungen(plan, anfragen):
    """Stoppt einen Neustart unter anderen Bedingungen. Neue Modelle und Varianten sind erlaubt."""
    # 1. Mit den Bedingungen vom ersten Start vergleichen
    umgebungsdatei = dateien.bestimme_umgebungsdatei(plan)
    umgebung = dateien.lade_json(umgebungsdatei)
    bisherige_anfragen = umgebung["anfragen"]
    geaendert = []
    if umgebung["aufloesung_dpi"] != plan.aufloesung_dpi:
        geaendert.append("Auflösung")
    if umgebung["zeitlimit_sekunden"] != plan.zeitlimit_sekunden:
        geaendert.append("Zeitlimit")
    for name, anfrage in anfragen.items():
        if name in bisherige_anfragen and bisherige_anfragen[name] != anfrage:
            geaendert.append(f"Prompt, Schema oder Modelleinstellungen von {name}")

    if geaendert:
        # join verbindet die Einträge zu einem Text, zum Beispiel "Auflösung, Zeitlimit".
        sys.exit(
            f"Der Lauf {plan.name} hat unter anderen Bedingungen begonnen. "
            f"Geändert: {', '.join(geaendert)}. Gib dem geänderten Plan einen neuen Namen."
        )

    # 2. Neue Modelle und Varianten nachtragen
    # update ergänzt die fehlenden Einträge.
    bisherige_anfragen.update(anfragen)
    dateien.speichere_json(umgebungsdatei, umgebung)
