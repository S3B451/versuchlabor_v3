"""Prüft, ob Leistungswerte richtig geladen und ausgewertet werden."""

from dataclasses import replace

import pandas

import dateien
import versuchsplan
from auswerten import bewertung, laden, zeiten
from tests import testhilfen


# pytest erkennt tmp_path und monkeypatch am Namen und übergibt sie selbst.
# tmp_path ist ein leerer Testordner. monkeypatch ersetzt Werte bis zum Ende des Tests.
def test_leistungswerte(tmp_path, monkeypatch):
    """Prüft, dass alle Werte einer Messung das Speichern und Laden unverändert überstehen."""
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    messung = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    # replace kopiert den Plan und ändert dabei die genannten Werte.
    plan = replace(versuchsplan.funktionstest, modelle=[messung.modell])
    testhilfen.speichere_testmessung(plan, messung)
    # Zwei Dataclasses sind gleich, wenn alle ihre Werte gleich sind.
    assert laden.lade_messungen(plan, [messung.beleg]) == [messung]


def test_messzeiten():
    """Prüft, welche Aufrufe in die Zeitkennzahlen eingehen."""
    # 1. Ein ungestörter Aufruf zählt.
    ungestoert = erstelle_testzeit(
        testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    )
    assert ungestoert.regulaer
    assert ungestoert.seitenklasse == "2–3"
    assert ungestoert.inferenz_sekunden == 1
    assert ungestoert.kontext_prozent == 20

    # 2. Jede dieser vier Störungen schließt einen Aufruf aus.
    timeout = testhilfen.erstelle_testmessung(None)
    timeout.fehler = "Timeout"
    tokenlimit = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    tokenlimit.stoppgrund = "length"
    ungueltiges_json = testhilfen.erstelle_testmessung("[")
    mit_wartezeit = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    mit_wartezeit.leistung.verbindungsversuche = 2

    messzeiten = [ungestoert]
    for messung in [timeout, tokenlimit, ungueltiges_json, mit_wartezeit]:
        # Die auffällige Dauer würde den Median verändern, wenn der Aufruf doch zählte.
        messung.leistung.bis_antwort_sekunden = 90
        messzeit = erstelle_testzeit(messung)
        assert not messzeit.regulaer, messung
        messzeiten.append(messzeit)

    # 3. Die Übersicht nennt alle fünf Aufrufe. Die Zeiten stammen nur vom ungestörten.
    # DataFrame ist eine Tabelle. Jede Messzeit wird eine Zeile.
    uebersicht = zeiten.erstelle_uebersicht(pandas.DataFrame(messzeiten))
    # set_index erlaubt die Auswahl einer Zeile über ihre Seitenklasse.
    je_klasse = uebersicht.set_index("seitenklasse")
    gesamt = je_klasse.loc["Gesamt"]
    assert gesamt["anzahl"] == 5
    assert gesamt["regulaer"] == 1
    assert gesamt["fehlschlaege"] == 3
    assert gesamt["bis_antwort_median_sekunden"] == 2


def erstelle_testzeit(messung) -> zeiten.Messzeit:
    """Prüft die Antwort und erstellt die Zeitzeile wie bei einer echten Auswertung."""
    gelesene_antwort = bewertung.pruefe_messung(
        antwort=messung.antwort, fehler=messung.fehler, stoppgrund=messung.stoppgrund
    )
    return zeiten.erstelle_messzeit(messung, gelesene_antwort)
