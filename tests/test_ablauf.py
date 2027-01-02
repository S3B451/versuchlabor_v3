"""Prüft Abbrüche beim Messen, die Trefferzahlen und die Berichtsdateien."""

import json
from dataclasses import replace
from unittest.mock import Mock

import httpx
import ollama
import pandas
import pytest

import dateien
import versuchsplan
from auswerten import ablauf, bewertung, laden, zaehlung
from messen import ablauf as messablauf
from messen import anfragebau, ollama_aufruf
from tests import testhilfen


# pytest stellt mit tmp_path einen Testordner bereit. monkeypatch ersetzt Werte bis zum Testende.
def test_tippfehler_im_plan(tmp_path, monkeypatch):
    """Prüft, dass eine unbekannte Variante den Lauf vor dem ersten Modellaufruf stoppt."""
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    # Mock ersetzt Ollama und merkt sich, ob es aufgerufen wurde.
    client = Mock()
    monkeypatch.setattr(ollama, "Client", client)
    # replace kopiert den Plan und ändert dabei die genannten Werte.
    plan = replace(versuchsplan.funktionstest, varianten=["G", "GG"])
    # raises besteht nur, wenn der angegebene Fehler auftritt.
    with pytest.raises(FileNotFoundError):
        messablauf.messe_modelle(plan)
    client.assert_not_called()


def test_abbruch_beim_aufwaermen(tmp_path, monkeypatch):
    """Prüft, dass nach einem Timeout beim Aufwärmen der erste Beleg offen bleibt."""
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    plan = replace(versuchsplan.funktionstest, aufloesung_dpi=20)
    # side_effect legt fest, welchen Fehler der Aufruf auslöst.
    verbindung = Mock()
    verbindung.chat.side_effect = httpx.ReadTimeout("Timeout")
    # match sucht den Text in der Fehlermeldung.
    with pytest.raises(SystemExit, match="Timeout"):
        messablauf.messe_offene_belege(
            plan=plan,
            modell="qwen3.5",
            belege=["SYN-01"],
            verbindung=verbindung,
            anfragen=anfragebau.erstelle_anfragen(plan),
        )
    verbindung.chat.assert_called_once()
    assert not dateien.bestimme_laufordner(plan).exists()


def test_ollama_nicht_erreichbar():
    """Prüft, dass ein Verbindungsfehler den Lauf sofort beendet."""
    verbindung = Mock()
    verbindung.chat.side_effect = ConnectionError("Ollama ist nicht erreichbar")
    anfrage = anfragebau.erstelle_anfrage("qwen3.5", "G")
    with pytest.raises(ConnectionError):
        ollama_aufruf.befrage_modell(verbindung, anfrage, bilder=[])
    verbindung.chat.assert_called_once()


def test_qualitaetsuebersicht():
    """Trennt dieselbe Rechnung nach Versuch, Modell und Variante."""
    plan = versuchsplan.funktionstest
    referenz = laden.lade_referenzwerte(plan, "SYN-01")
    treffer = testhilfen.erstelle_testmessung(json.dumps(referenz))
    fehler = testhilfen.erstelle_testmessung("{}")
    messungen = [
        fehler,
        replace(treffer, modell="zweites_modell"),
        replace(fehler, variante="I"),
        replace(fehler, versuch="zweiter_versuch"),
        replace(fehler, modell="zweites_modell", beleg="SYN-04"),
    ]

    vergleiche = []
    for messung in messungen:
        antwort = bewertung.lies_antwort(messung.antwort)
        vergleiche.extend(ablauf.vergleiche_felder(plan, messung, antwort))
    je_beleg = zaehlung.zaehle_je_beleg(pandas.DataFrame(vergleiche))
    uebersicht = zaehlung.erstelle_uebersicht(je_beleg, geplant=2)

    # tolist liefert die Werte einer Spalte in der Reihenfolge der Messungen.
    assert je_beleg["beleg"].tolist() == ["SYN-01"] * 4 + ["SYN-04"]
    assert je_beleg["richtig"].tolist() == [0, 8, 0, 0, 0]
    assert uebersicht["gemessen"].tolist() == [1, 2, 1, 1]
    assert uebersicht["geplant"].tolist() == [2, 2, 2, 2]
    assert uebersicht["messungen_komplett"].tolist() == [0, 1, 0, 0]
    assert uebersicht["quote_prozent"].tolist() == [0, 50, 0, 0]


# capsys sammelt die Ausgaben von print.
def test_auswertung(tmp_path, monkeypatch, capsys):
    """Prüft, dass ein unvollständiger Lauf nur die Excel-Datei erzeugt."""
    # 1. Ein leeres JSON-Objekt ergibt einen Schemafehler, ein Timeout einen technischen Fehler.
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path / "laeufe")
    plan = replace(versuchsplan.funktionstest, modelle=["testmodell"], varianten=["G", "I", "F"])
    auswahl = {"batch": plan.batch, "belege": ["SYN-01"]}
    dateien.speichere_json(dateien.bestimme_auswahldatei(plan), auswahl)
    leere_ausgabe = testhilfen.erstelle_testmessung("{}")
    testhilfen.speichere_testmessung(plan, leere_ausgabe)
    technischer_fehler = testhilfen.erstelle_testmessung(None)
    technischer_fehler.variante = "I"
    technischer_fehler.fehler = "Timeout"
    testhilfen.speichere_testmessung(plan, technischer_fehler)

    # 2. Beide Fehler zählen als Messung. Die Messung von F fehlt noch.
    ablauf.werte_messungen_aus(plan, tmp_path / "berichte")
    ausgabe = capsys.readouterr().out
    assert "Ausgewertete Messungen: 2 von 3." in ausgabe
    assert "quote_prozent" in ausgabe
    assert "SYN-01, testmodell, Variante I: Timeout" in ausgabe

    # iterdir liefert alle Einträge im Ausgabeordner.
    ordner = tmp_path / "berichte"
    assert list(ordner.iterdir()) == [ordner / "auswertung.xlsx"]
