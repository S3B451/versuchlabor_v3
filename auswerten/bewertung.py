"""Vergleicht die Antwort eines Modells mit den Referenzwerten."""

import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from functools import partial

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
    Bei '{"IBAN": "DE12", "IBAN": null}' verwerfen wir die ganze Antwort.
    Sonst bliebe nur null übrig und das Feld könnte fälschlich als „Richtig leer“ zählen.
    """
    if antwort is None:
        return GeleseneAntwort(ausgabe={}, fehler="Keine Antwort gespeichert")

    # 1. Den Antworttext lesen, ohne doppelte Schlüssel oder Nachkommastellen zu verlieren
    # Beim Lesen füllt der JSON-Decoder diese beiden Listen. Anschließend prüfen wir sie.
    doppelte_schluessel = []
    ungueltige_zahlen = []
    try:
        ausgabe = lies_json_wert(antwort, doppelte_schluessel, ungueltige_zahlen)
    except json.JSONDecodeError as fehler:
        hinweis = f"Ungültiges JSON in Zeile {fehler.lineno}, Spalte {fehler.colno}"
        return GeleseneAntwort(ausgabe={}, fehler=hinweis)
    # Extrem große Exponenten kann auch Decimal nicht darstellen.
    except InvalidOperation:
        return GeleseneAntwort(ausgabe={}, fehler="Dezimalzahl außerhalb des Wertebereichs")

    # 2. Nur eindeutige JSON-Objekte zur Feldbewertung weitergeben
    if doppelte_schluessel:
        hinweis = f"Doppelter Schlüssel {doppelte_schluessel[0]}"
        return GeleseneAntwort(ausgabe={}, fehler=hinweis)
    if ungueltige_zahlen:
        hinweis = f"Ungültige JSON-Zahl {ungueltige_zahlen[0]}"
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


def lies_json_wert(antwort, doppelte_schluessel, ungueltige_zahlen) -> object:
    """Liest JSON und sammelt Auffälligkeiten in den beiden Listen der aktuellen Antwort."""
    # Über object_pairs_hook ruft json.loads für jedes Objekt unsere Funktion auf.
    # Sie bekommt alle Paare der Reihe nach, zum Beispiel [("IBAN", "DE12"), ("IBAN", None)].
    # partial gibt ihr vorab die Liste mit, in die sie beim zweiten „IBAN“ den Namen einträgt.
    lese_felder = partial(sammle_felder, doppelte_schluessel=doppelte_schluessel)

    # Decimal liest die Ziffern direkt aus dem Text. Über float könnte zum Beispiel
    # aus 132.690000000000003 schon vor dem Vergleich 132.69 werden.
    # JSON verbietet NaN und Infinity. Python akzeptiert sie, ruft aber parse_constant auf.
    # Wir übergeben append ohne Klammern. So trägt der Decoder den Namen in die Liste ein.
    return json.loads(
        s=antwort,
        object_pairs_hook=lese_felder,
        parse_float=Decimal,
        parse_constant=ungueltige_zahlen.append,
    )


def sammle_felder(paare, doppelte_schluessel):
    """Hält doppelte Schlüssel fest, bevor der letzte Wert den ersten überschreibt."""
    felder = {}
    for schluessel, wert in paare:
        if schluessel in felder:
            doppelte_schluessel.append(schluessel)
        felder[schluessel] = wert
    return felder
