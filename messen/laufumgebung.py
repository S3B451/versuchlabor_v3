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


def pruefe_versuchsbedingungen(plan, belege, anfragen):
    """Stoppt einen Neustart, wenn frühere Messungen unter anderen Bedingungen entstanden sind."""
    abweichungen = []

    # 1. Auflösung und Zeitlimit stehen in umgebung.json. Beim ersten Start fehlt die Datei noch.
    umgebungsdatei = dateien.bestimme_umgebungsdatei(plan)
    if umgebungsdatei.is_file():
        umgebung = dateien.lade_json(umgebungsdatei)
        bisherige_dpi = umgebung["aufloesung_dpi"]
        if bisherige_dpi != plan.aufloesung_dpi:
            abweichungen.append(
                f"Auflösung: bisher {bisherige_dpi} DPI, jetzt {plan.aufloesung_dpi} DPI"
            )
        bisheriges_zeitlimit = umgebung["zeitlimit_sekunden"]
        if bisheriges_zeitlimit != plan.zeitlimit_sekunden:
            abweichungen.append(
                f"Zeitlimit: bisher {bisheriges_zeitlimit} s, jetzt {plan.zeitlimit_sekunden} s"
            )

    # 2. Prompt, Schema und Modelleinstellungen stehen als Anfrage in jeder Messdatei
    for modell in plan.modelle:
        for variante in plan.varianten:
            if wurde_anders_gemessen(
                plan=plan,
                modell=modell,
                belege=belege,
                variante=variante,
                anfrage=anfragen[(modell, variante)],
            ):
                abweichungen.append(
                    f"{modell}, Variante {variante}: Prompt, Schema oder Einstellungen geändert"
                )

    # 3. Abweichungen melden und den Start abbrechen
    if abweichungen:
        for abweichung in abweichungen:
            print(abweichung)
        sys.exit(
            f"Der Lauf {plan.name} wurde unter anderen Bedingungen begonnen. "
            "Gib dem geänderten Plan einen neuen Namen."
        )


def wurde_anders_gemessen(plan, modell, belege, variante, anfrage):
    """Vergleicht die heutige Anfrage mit den Anfragen aller vorhandenen Messungen."""
    for beleg in belege:
        messdatei = dateien.bestimme_messdatei(
            plan=plan, modell=modell, beleg=beleg, variante=variante
        )
        if not messdatei.is_file():
            continue
        messinhalt = dateien.lade_messinhalt(messdatei)
        # Eine beschädigte Messdatei meldet später die Auswertung.
        if messinhalt is None:
            continue
        if messinhalt["anfrage"] != anfrage:
            return True
    return False


def speichere_umgebung(plan):
    """Hält beim ersten Start fest, womit gemessen wird."""
    lauf = Laufumgebung(
        aufloesung_dpi=plan.aufloesung_dpi,
        zeitlimit_sekunden=plan.zeitlimit_sekunden,
        ollama_version=ollama_aufruf.lies_ollama_version(),
    )
    # JSON kennt keine Dataclasses. asdict macht daraus ein Dictionary.
    dateien.speichere_json(dateien.bestimme_umgebungsdatei(plan), asdict(lauf))
