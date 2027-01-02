"""Vergleicht die Antwort eines Modells mit den Referenzwerten."""

import json
from dataclasses import dataclass

from auswerten import normalisierung

FELDER = [
    "Rechnungsnummer",
    "Rechnungsteller",
    "IBAN",
    "Rechnungsdatum",
    "Leistungsdatum",
    "Leistungsdatum_von",
    "Leistungsdatum_bis",
    "Betrag_Brutto",
]

TECHNISCH_FEHLEND = "Technisch fehlend"
RICHTIG_LEER = "Richtig leer"
ZUSAETZLICH_BEFUELLT = "Zusätzlich befüllt"
AUSGELASSEN = "Ausgelassen"
RICHTIG_BEFUELLT = "Richtig befüllt"
FALSCHER_INHALT = "Falscher Inhalt"

TREFFER = [RICHTIG_BEFUELLT, RICHTIG_LEER]


# @dataclass hält das Ergebnis der Prüfung fest. Bei einem Fehler bleibt die Ausgabe leer.
@dataclass
class GeleseneAntwort:
    ausgabe: dict
    fehler: str | None


def pruefe_messung(antwort, fehler) -> GeleseneAntwort:
    """Liefert die auswertbaren Felder oder den Grund, warum die Messung keine Treffer erhält."""
    if fehler is not None:
        return GeleseneAntwort(ausgabe={}, fehler=fehler)
    return lies_antwort(antwort)


def lies_antwort(antwort) -> GeleseneAntwort:
    """Liest die Antwort und prüft, ob sie genau die acht erwarteten Schlüssel enthält.

    Bei "IBAN": null ist der Schlüssel vorhanden und sein Wert ist None.
    """
    # 1. Das JSON-Objekt einlesen und dabei doppelte Schlüssel und unzulässige Zahlen erkennen
    # object_pairs_hook erhält die Schlüssel und Werte, bevor Python doppelte Einträge ersetzt.
    # parse_constant wird nur für NaN, Infinity und -Infinity ohne Anführungszeichen aufgerufen.
    try:
        ausgabe = json.loads(
            antwort,
            object_pairs_hook=erstelle_json_objekt,
            parse_constant=melde_ungueltige_zahl,
        )
    except json.JSONDecodeError as fehler:
        hinweis = f"Ungültiges JSON in Zeile {fehler.lineno}, Spalte {fehler.colno}"
        return GeleseneAntwort(ausgabe={}, fehler=hinweis)
    except ValueError as fehler:
        return GeleseneAntwort(ausgabe={}, fehler=str(fehler))

    # isinstance unterscheidet ein Objekt von anderen JSON-Werten wie Zahlen und Listen.
    if not isinstance(ausgabe, dict):
        return GeleseneAntwort(ausgabe={}, fehler="Die Antwort ist kein JSON-Objekt")

    # 2. Alle fehlenden und zusätzlichen Schlüssel zusammen melden
    abweichungen = []
    for feld in FELDER:
        if feld not in ausgabe:
            abweichungen.append(f"Schlüssel „{feld}“ fehlt.")
    for schluessel in ausgabe:
        if schluessel not in FELDER:
            abweichungen.append(f"Zusätzlicher Schlüssel „{schluessel}“.")
    if abweichungen:
        # join verbindet die Hinweise mit je einem Leerzeichen.
        hinweis = "Schemafehler. " + " ".join(abweichungen)
        return GeleseneAntwort(ausgabe={}, fehler=hinweis)
    return GeleseneAntwort(ausgabe=ausgabe, fehler=None)


def erstelle_json_objekt(paare) -> dict:
    """Erstellt ein Dictionary und bricht beim ersten doppelten Schlüssel ab."""
    objekt = {}
    for schluessel, wert in paare:
        if schluessel in objekt:
            # raise bricht das Einlesen dieser Antwort ab. lies_antwort übernimmt den Hinweis.
            raise ValueError(f"Schemafehler. Doppelter Schlüssel „{schluessel}“.")
        objekt[schluessel] = wert
    return objekt


def melde_ungueltige_zahl(wert):
    """Bricht das Einlesen bei einer in JSON unzulässigen Zahl ab."""
    raise ValueError(f"Ungültiges JSON. {wert} ist keine zulässige Zahl.")


def beurteile_feld(feld, soll, ausgabe):
    """Vergleicht ein ausgegebenes Feld mit dem Referenzwert."""
    if feld not in ausgabe:
        return TECHNISCH_FEHLEND

    ist = ausgabe[feld]
    if soll is None and ist is None:
        return RICHTIG_LEER
    if soll is None:
        return ZUSAETZLICH_BEFUELLT
    if ist is None:
        return AUSGELASSEN

    soll_einheitlich = normalisierung.vereinheitliche(feld, soll)
    ist_einheitlich = normalisierung.vereinheitliche(feld, ist)
    if soll_einheitlich == ist_einheitlich:
        return RICHTIG_BEFUELLT
    return FALSCHER_INHALT
