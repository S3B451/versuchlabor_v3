"""Prüft Sonderfälle, die der Vergleich mit den Archivurteilen allein nicht abdeckt."""

from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import dateien
import versuchsplan
from auswerten import ablauf, bewertung, laden, normalisierung


def pruefe_betraege():
    """Prüft Vorzeichen, Tausenderpunkte und die Genauigkeit von JSON-Zahlen."""
    # assert beendet die Prüfung an der ersten Zeile, deren Bedingung nicht stimmt.
    assert normalisierung.vereinheitliche_betrag("1.234,50 €") == "1234.50"
    assert normalisierung.vereinheitliche_betrag("€ -491,05") == "-491.05"
    assert normalisierung.vereinheitliche_betrag("10047.6") == "10047.60"
    assert normalisierung.vereinheitliche_betrag("132,69 + 19 %") == "132,69 + 19 %"

    # Die Anführungszeichen in der Antwort entscheiden über die Bedeutung des Punkts.
    als_text = bewertung.lies_antwort('{"Betrag_Brutto": "18.445"}')
    als_zahl = bewertung.lies_antwort('{"Betrag_Brutto": 18.445}')
    assert normalisierung.vereinheitliche_betrag(als_text.ausgabe["Betrag_Brutto"]) == "18445.00"
    assert normalisierung.vereinheitliche_betrag(als_zahl.ausgabe["Betrag_Brutto"]) == "18.445"

    # Mit float ginge die letzte Ziffer verloren. Das ergäbe einen falschen Treffer.
    gelesene_antwort = bewertung.lies_antwort('{"Betrag_Brutto": 132.690000000000003}')
    urteil = bewertung.beurteile_feld("Betrag_Brutto", "132.69", gelesene_antwort.ausgabe)
    assert urteil == bewertung.FALSCHER_INHALT


def pruefe_schreibweisen():
    """Prüft Kalendertage, Namen und mehrfach angegebene Konten."""
    assert normalisierung.vereinheitliche_datum("8. Juli 2026") == "08.07.2026"
    assert normalisierung.vereinheitliche_datum("29.02.24") == "29.02.2024"
    assert normalisierung.vereinheitliche_datum("29.02.23") == "29.02.23"
    assert normalisierung.vereinheitliche_datum("08.07/26") == "08.07/26"
    assert normalisierung.vereinheitliche_namen("Groß  GmbH") == "gross gmbh"

    # \n steht für einen Zeilenumbruch. Beide Einträge für DE12 müssen erhalten bleiben.
    ibans = ["de34", "de\n12", "DE 12"]
    assert normalisierung.vereinheitliche_ibans(ibans) == ["DE12", "DE12", "DE34"]


def pruefe_antworten():
    """Unterscheidet fehlende Felder, leere Werte und unbrauchbare Antworten."""
    assert bewertung.beurteile_feld("IBAN", None, {}) == bewertung.TECHNISCH_FEHLEND
    assert bewertung.beurteile_feld("IBAN", None, {"IBAN": None}) == bewertung.RICHTIG_LEER
    assert bewertung.beurteile_feld("IBAN", None, {"IBAN": []}) == bewertung.ZUSAETZLICH_BEFUELLT

    unbrauchbare_antworten = [
        '{"IBAN": "DE12", "IBAN": null}',  # Doppelter Schlüssel
        '{"Betrag_Brutto": NaN}',  # Ungültige JSON-Zahl
        "[",  # Abgebrochene Antwort
        "[]",  # Liste statt Objekt
    ]
    for antwort in unbrauchbare_antworten:
        gelesene_antwort = bewertung.lies_antwort(antwort)
        # Hinter dem Komma steht der Text, den Python bei einem Fehlschlag anzeigt.
        assert gelesene_antwort.fehler is not None, antwort
        assert gelesene_antwort.ausgabe == {}, antwort

    # Auch eine lesbare Teilantwort darf am Tokenlimit keinen Treffer erhalten.
    teilantwort = bewertung.pruefe_messung(
        antwort='{"IBAN": null}', fehler=None, stoppgrund="length"
    )
    assert teilantwort.fehler == "Tokenlimit erreicht"
    assert teilantwort.ausgabe == {}


def pruefe_exakte_treffer():
    """Unterscheidet bei SYN-01 exakte Treffer von Treffern nach dem Vereinheitlichen."""
    # 1. Beide Referenzwerte für den Leistungszeitraum sind leer. Das Modell liefert nur einen.
    messung = laden.GespeicherteMessung(
        modell="testmodell",
        belegnummer=1,
        variante="G",
        antwort='{"Leistungsdatum_von": null, "Betrag_Brutto": 132.69}',
        stoppgrund="stop",
        fehler=None,
        sekunden=None,
    )

    # 2. Jeden Vergleich über seinen Feldnamen nachschlagen
    je_feld = {}
    for vergleich in ablauf.vergleiche_felder(messung):
        je_feld[vergleich.feld] = vergleich
    assert je_feld["Leistungsdatum_von"].exakt
    assert not je_feld["Leistungsdatum_bis"].exakt

    # Die Referenz enthält den Text "132.69". Die Zahl stimmt erst nach dem Vereinheitlichen.
    assert je_feld["Betrag_Brutto"].richtig
    assert not je_feld["Betrag_Brutto"].exakt


def pruefe_messdateien():
    """Wertet denselben Testlauf mit zwei, einer und schließlich keiner Messung aus."""
    # TemporaryDirectory entfernt am Ende alle Testdateien. StringIO sammelt die Meldungen,
    # damit erwartete Fehler aus dem Test nicht wie Probleme im echten Archiv aussehen.
    with TemporaryDirectory() as testordner, redirect_stdout(StringIO()) as meldungen:
        # 1. replace kopiert den Plan. Nur die Kopie liest aus dem Testordner.
        ordner = Path(testordner)
        plan = replace(
            versuchsplan.funktionstest,
            name="sonderfall",
            messordner=ordner,
            modelle=["testmodell"],
            belege=[1],
            varianten=["G", "I"],
        )
        datei_g = dateien.bestimme_messdatei(
            plan=plan, modell="testmodell", belegnummer=1, variante="G"
        )
        datei_i = dateien.bestimme_messdatei(
            plan=plan, modell="testmodell", belegnummer=1, variante="I"
        )
        berichtsordner = ordner / "berichte"

        # 2. Die leere Modellausgabe und der technische Fehler zählen beide als Messung.
        dateien.speichere_json(datei_g, {"antwort": "{}"})
        dateien.speichere_json(datei_i, {"fehler": "Timeout"})
        ablauf.werte_messungen_aus(plan, berichtsordner)
        assert (berichtsordner / "felder_G.png").is_file()
        assert (berichtsordner / "felder_I.png").is_file()

        # 3. Die Messdatei von I ist jetzt beschädigt. Nur ihr Diagramm muss verschwinden.
        eigenes_bild = berichtsordner / "felder_notizen.png"
        eigenes_bild.write_bytes(b"Notizen")
        datei_i.write_text("{", encoding="utf-8")
        ablauf.werte_messungen_aus(plan, berichtsordner)
        assert str(datei_i) in meldungen.getvalue()
        assert not (berichtsordner / "felder_I.png").exists()
        assert (berichtsordner / "felder_G.png").is_file()
        assert (berichtsordner / "auswertung.xlsx").is_file()
        assert (berichtsordner / "rangliste.png").is_file()

        # 4. Gültiges JSON allein belegt noch keine Messung.
        ungueltige_messdateien = [
            "null",  # Kein Objekt
            "[]",  # Liste statt Objekt
            "{}",  # Weder Antwort noch Fehler
            '{"antwort": {}}',  # Antwort ist kein Text
            '{"antwort": "{}", "fehler": "Timeout"}',  # Antwort und Fehler zugleich
            '{"antwort": "{}", "sekunden": []}',  # Liste statt Zahl
            '{"antwort": "{}", "sekunden": true}',  # Wahrheitswert statt Zahl
            '{"antwort": "{}", "sekunden": -1}',  # Negative Dauer
        ]
        for messinhalt in ungueltige_messdateien:
            datei_g.write_text(messinhalt, encoding="utf-8")
            assert laden.lade_messungen(plan) == [], messinhalt

        # 5. Ohne Messungen bleibt nur das eigene Bild im Berichtsordner.
        ablauf.werte_messungen_aus(plan, berichtsordner)
        assert not (berichtsordner / "felder_G.png").exists()
        assert not (berichtsordner / "auswertung.xlsx").exists()
        assert not (berichtsordner / "rangliste.png").exists()
        assert eigenes_bild.read_bytes() == b"Notizen"
        assert datei_i.read_text(encoding="utf-8") == "{"
