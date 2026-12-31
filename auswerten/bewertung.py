"""Vergleicht die Antwort eines Modells mit den Referenzwerten."""

import json
from dataclasses import dataclass
from decimal import Decimal

import messwerte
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


# Das Feldurteil beschreibt den Treffer. Der Fehler erklärt, warum eine ganze Antwort fehlt.
@dataclass
class GeleseneAntwort:
    ausgabe: dict
    fehler: str | None


def pruefe_messung(antwort, fehler, stoppgrund) -> GeleseneAntwort:
    """Liefert die auswertbaren Felder oder den Grund, warum die Messung keine Treffer erhält."""
    if fehler is not None:
        return GeleseneAntwort(ausgabe={}, fehler=fehler)
    # Eine Teilantwort kann gültiges JSON sein. Am Tokenlimit zählt trotzdem kein Feld.
    if stoppgrund == messwerte.TOKENLIMIT:
        return GeleseneAntwort(ausgabe={}, fehler="Tokenlimit erreicht")
    return lies_antwort(antwort)


def lies_antwort(antwort) -> GeleseneAntwort:
    """Liest die Felder aus dem Antworttext und nennt unbrauchbare Antworten.

    Aus '{"IBAN": null}' wird die Ausgabe {"IBAN": None} ohne Fehler.
    """
    if antwort is None:
        return GeleseneAntwort(ausgabe={}, fehler="Keine Antwort gespeichert")

    try:
        # Decimal liest die Ziffern direkt aus dem Text. Über float könnte zum Beispiel
        # aus 132.690000000000003 schon vor dem Vergleich 132.69 werden.
        ausgabe = json.loads(antwort, parse_float=Decimal)
    except json.JSONDecodeError as fehler:
        hinweis = f"Ungültiges JSON in Zeile {fehler.lineno}, Spalte {fehler.colno}"
        return GeleseneAntwort(ausgabe={}, fehler=hinweis)
    # isinstance unterscheidet ein Objekt von anderen JSON-Werten wie Zahlen und Listen.
    if not isinstance(ausgabe, dict):
        return GeleseneAntwort(ausgabe={}, fehler="Die Antwort ist kein JSON-Objekt")
    return GeleseneAntwort(ausgabe=ausgabe, fehler=None)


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
