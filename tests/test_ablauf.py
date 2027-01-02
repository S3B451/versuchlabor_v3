"""Prüft den Abbruch ohne Ollama und die Berichtsdateien."""

from dataclasses import replace
from unittest.mock import Mock

import pytest

import dateien
import versuchsplan
from auswerten import ablauf
from messen import anfragebau, ollama_aufruf
from tests import testhilfen


def test_ollama_nicht_erreichbar():
    """Prüft, dass ein Verbindungsfehler den Lauf sofort beendet."""
    # Mock ersetzt Ollama. side_effect legt fest, welchen Fehler der Aufruf auslöst.
    verbindung = Mock()
    verbindung.chat.side_effect = ConnectionError("Ollama ist nicht erreichbar")
    anfragen = anfragebau.erstelle_anfragen(versuchsplan.funktionstest)
    # raises besteht nur, wenn der angegebene Fehler auftritt.
    with pytest.raises(ConnectionError):
        ollama_aufruf.befrage_modell(verbindung, anfragen["qwen3.5/G"], bilder=[])
    verbindung.chat.assert_called_once()


# pytest erkennt tmp_path, monkeypatch und capsys am Namen und übergibt sie selbst.
# tmp_path ist ein leerer Testordner. monkeypatch ersetzt Werte bis zum Ende des Tests.
# capsys sammelt die Ausgaben von print.
def test_auswertung(tmp_path, monkeypatch, capsys):
    """Wertet einen kleinen Lauf aus, vom Laden bis zu Excel und Diagrammen."""
    # 1. Ein leeres JSON-Objekt ergibt einen Schemafehler, ein Timeout einen technischen Fehler.
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path / "laeufe")
    # replace kopiert den Plan und ändert dabei die genannten Werte.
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
    assert "Ausgewertete Messungen: 2 von 3." in capsys.readouterr().out

    # 3. Die Berichtsdateien prüfen. Für F darf es noch kein Felddiagramm geben.
    # iterdir liefert die Einträge des Ordners.
    berichte = []
    for pfad in sorted((tmp_path / "berichte").iterdir()):
        berichte.append(pfad.name)
    assert berichte == ["auswertung.xlsx", "felder_G.png", "felder_I.png", "rangliste.png"]
