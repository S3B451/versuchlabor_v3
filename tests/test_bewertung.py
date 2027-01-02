"""Prüft, ob Schreibweisen richtig angeglichen und Felder richtig beurteilt werden."""

import json

import versuchsplan
from auswerten import ablauf, bewertung, normalisierung
from tests import testhilfen


def test_betraege():
    """Prüft Vorzeichen, Tausenderpunkte und JSON-Zahlen."""
    # assert beendet die Prüfung an der ersten Zeile, deren Bedingung nicht stimmt.
    assert normalisierung.vereinheitliche_betrag("1.234,50 €") == "1234.50"
    assert normalisierung.vereinheitliche_betrag("€ -491,05") == "-491.05"
    assert normalisierung.vereinheitliche_betrag("10047.6") == "10047.60"
    assert normalisierung.vereinheitliche_betrag("1,234.50 EUR") == "1234.50"
    assert normalisierung.vereinheitliche_betrag("18.445,-") == "18445.00"
    assert normalisierung.vereinheitliche_betrag("132,69 + 19 %") == "132,69 + 19 %"

    # Die Anführungszeichen in der Antwort entscheiden über die Bedeutung des Punkts.
    ausgabe = json.loads(testhilfen.VOLLSTAENDIGE_ANTWORT)
    ausgabe["Betrag_Brutto"] = "18.445"
    als_text = bewertung.lies_antwort(json.dumps(ausgabe))
    ausgabe["Betrag_Brutto"] = 18.445
    als_zahl = bewertung.lies_antwort(json.dumps(ausgabe))
    assert normalisierung.vereinheitliche_betrag(als_text.ausgabe["Betrag_Brutto"]) == "18445.00"
    assert normalisierung.vereinheitliche_betrag(als_zahl.ausgabe["Betrag_Brutto"]) == "18.445"

    # Ein Cent-Bruchteil zu viel ist falsch, denn das Labor rundet nie.
    urteil = bewertung.beurteile_feld("Betrag_Brutto", "132.69", {"Betrag_Brutto": 132.6901})
    assert urteil == bewertung.FALSCHER_INHALT


def test_schreibweisen():
    """Prüft Kalendertage, Namen und mehrfach angegebene Konten."""
    assert normalisierung.vereinheitliche_datum("8. Juli 2026") == "08.07.2026"
    assert normalisierung.vereinheitliche_datum("2026-07-08") == "08.07.2026"
    assert normalisierung.vereinheitliche_datum("29.02.24") == "29.02.2024"
    assert normalisierung.vereinheitliche_datum("29.02.23") == "29.02.23"
    assert normalisierung.vereinheitliche_datum("08.07/26") == "08.07/26"
    assert normalisierung.vereinheitliche_namen("Groß  GmbH") == "gross gmbh"

    # \n steht für einen Zeilenumbruch. Beide Einträge für DE12 müssen erhalten bleiben.
    ibans = ["de34", "de\n12", "DE 12"]
    assert normalisierung.vereinheitliche_ibans(ibans) == ["DE12", "DE12", "DE34"]

    # Jedes Feld muss bei seiner Regel ankommen. Rechnungsnummern bleiben unverändert.
    assert normalisierung.vereinheitliche("Betrag_Brutto", "12,5") == "12.50"
    assert normalisierung.vereinheitliche("Leistungsdatum_von", "08.07.26") == "08.07.2026"
    assert normalisierung.vereinheitliche("IBAN", ["de 12"]) == ["DE12"]
    assert normalisierung.vereinheitliche("Rechnungsteller", "GROSS") == "gross"
    assert normalisierung.vereinheitliche("Rechnungsnummer", "re 08.07.26") == "re 08.07.26"


def test_antworten():
    """Unterscheidet fehlende Felder, leere Werte und unbrauchbare Antworten."""
    assert bewertung.beurteile_feld("IBAN", None, {}) == bewertung.TECHNISCH_FEHLEND
    assert bewertung.beurteile_feld("IBAN", None, {"IBAN": None}) == bewertung.RICHTIG_LEER
    assert bewertung.beurteile_feld("IBAN", None, {"IBAN": []}) == bewertung.ZUSAETZLICH_BEFUELLT

    unbrauchbare_antworten = [
        "[",  # Abgebrochene Antwort
        "[]",  # Liste statt Objekt
    ]
    for antwort in unbrauchbare_antworten:
        gelesene_antwort = bewertung.lies_antwort(antwort)
        # Hinter dem Komma steht der Text, den Python bei einem Fehlschlag anzeigt.
        assert gelesene_antwort.fehler is not None, antwort
        assert gelesene_antwort.ausgabe == {}, antwort


def test_fehlender_schluessel():
    """Prüft, dass auch bei leerem Referenzwert ein fehlender Schlüssel alle Treffer kostet."""
    ausgabe = json.loads(testhilfen.VOLLSTAENDIGE_ANTWORT)
    del ausgabe["Leistungsdatum_bis"]
    messung = testhilfen.erstelle_testmessung(json.dumps(ausgabe))
    antwort = bewertung.lies_antwort(messung.antwort)
    assert antwort.fehler == "Schemafehler. Schlüssel „Leistungsdatum_bis“ fehlt."
    for vergleich in ablauf.vergleiche_felder(versuchsplan.funktionstest, messung, antwort):
        assert vergleich.ursache == antwort.fehler
        assert not vergleich.richtig
        assert not vergleich.exakt


def test_zusaetzlicher_schluessel():
    """Prüft, dass auch ein zusätzlicher Schlüssel mit null die Antwort ungültig macht."""
    ausgabe = json.loads(testhilfen.VOLLSTAENDIGE_ANTWORT)
    ausgabe["Kommentar"] = None
    antwort = bewertung.lies_antwort(json.dumps(ausgabe))
    assert antwort.fehler == "Schemafehler. Zusätzlicher Schlüssel „Kommentar“."
    assert antwort.ausgabe == {}


def test_doppelter_schluessel():
    """Prüft, dass auch zwei gleiche Werte für denselben Schlüssel unzulässig sind."""
    # replace fügt die zweite IBAN direkt im Text ein. Ein Dictionary könnte nur eine speichern.
    doppelte_iban = testhilfen.VOLLSTAENDIGE_ANTWORT.replace("{", '{"IBAN": null, ', 1)
    antwort = bewertung.lies_antwort(doppelte_iban)
    assert antwort.fehler == "Schemafehler. Doppelter Schlüssel „IBAN“."
    assert antwort.ausgabe == {}


def test_ungueltige_json_zahlen():
    """Unterscheidet unzulässige Zahlen von gleichlautenden Texten."""
    ausgabe = json.loads(testhilfen.VOLLSTAENDIGE_ANTWORT)
    for wert in ["NaN", "Infinity", "-Infinity"]:
        ausgabe["Betrag_Brutto"] = wert
        als_text = json.dumps(ausgabe)
        assert bewertung.lies_antwort(als_text).fehler is None

        ohne_anfuehrungszeichen = als_text.replace(f'"{wert}"', wert)
        antwort = bewertung.lies_antwort(ohne_anfuehrungszeichen)
        assert antwort.fehler == f"Ungültiges JSON. {wert} ist keine zulässige Zahl."
        assert antwort.ausgabe == {}


def test_exakte_treffer():
    """Unterscheidet bei SYN-01 exakte Treffer von Treffern nach dem Vereinheitlichen."""
    # 1. Beide Referenzwerte für den Leistungszeitraum sind leer. Das Modell füllt einen aus.
    ausgabe = json.loads(testhilfen.VOLLSTAENDIGE_ANTWORT)
    ausgabe["Leistungsdatum_bis"] = "08.07.2026"
    ausgabe["Betrag_Brutto"] = 132.69
    messung = testhilfen.erstelle_testmessung(json.dumps(ausgabe))

    # 2. Jeden Vergleich über seinen Feldnamen nachschlagen
    je_feld = {}
    gelesene_antwort = bewertung.lies_antwort(messung.antwort)
    for vergleich in ablauf.vergleiche_felder(
        versuchsplan.funktionstest, messung, gelesene_antwort
    ):
        je_feld[vergleich.feld] = vergleich
    assert je_feld["Leistungsdatum_von"].exakt
    assert not je_feld["Leistungsdatum_bis"].exakt

    # Die Referenz enthält den Text "132.69". Die Zahl stimmt erst nach dem Vereinheitlichen.
    assert je_feld["Betrag_Brutto"].richtig
    assert not je_feld["Betrag_Brutto"].exakt
