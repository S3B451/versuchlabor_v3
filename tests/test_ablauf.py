"""Prüft den Neustart eines Laufs und eine vollständige Auswertung."""

from dataclasses import replace

import pytest

import dateien
import versuchsplan
from auswerten import ablauf
from messen import anfragebau, laufumgebung, ollama_aufruf
from tests import testhilfen


# pytest erkennt tmp_path und monkeypatch am Namen und übergibt sie selbst.
# tmp_path ist ein leerer Testordner. monkeypatch ersetzt Werte bis zum Ende des Tests.
def test_versuchsbedingungen(tmp_path, monkeypatch):
    """Prüft, dass ein Lauf nur unter unveränderten Bedingungen weitergeht."""
    # 1. Den ersten Start nachstellen
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    # Statt Ollama zu fragen, liefert die ersetzte Funktion eine feste Version.
    # lambda ist eine Funktion in einer Zeile.
    monkeypatch.setattr(ollama_aufruf, "lies_ollama_version", lambda: "1.0")
    plan = versuchsplan.funktionstest
    anfragen = anfragebau.erstelle_anfragen(plan)
    laufumgebung.speichere_umgebung(plan, anfragen)

    # 2. Mit einer neuen Variante darf der Lauf weitergehen. Ein Abbruch ließe den Test scheitern.
    # replace kopiert den Plan und ändert dabei die genannten Werte.
    anfragen = anfragebau.erstelle_anfragen(replace(plan, varianten=["G", "I"]))
    laufumgebung.pruefe_versuchsbedingungen(plan, anfragen)

    # 3. Andere Bedingungen stoppen den Lauf.
    # raises besteht nur, wenn der Block mit dem genannten Fehler endet. sys.exit löst
    # SystemExit aus. match sucht den Text in der Fehlermeldung.
    with pytest.raises(SystemExit, match="Auflösung"):
        laufumgebung.pruefe_versuchsbedingungen(replace(plan, aufloesung_dpi=300), anfragen)
    with pytest.raises(SystemExit, match="Zeitlimit"):
        laufumgebung.pruefe_versuchsbedingungen(replace(plan, zeitlimit_sekunden=60), anfragen)
    # Auch die nachgetragene Variante I ist jetzt festgelegt.
    anfragen["qwen3.5/I"]["messages"][0]["content"] = "Geänderter Systemtext"
    with pytest.raises(SystemExit, match="Prompt, Schema oder Modelleinstellungen von qwen3.5/I"):
        laufumgebung.pruefe_versuchsbedingungen(plan, anfragen)


# capsys sammelt alles, was print ausgibt.
def test_auswertung(tmp_path, monkeypatch, capsys):
    """Wertet einen kleinen Lauf aus, vom Laden bis zu Excel und Diagrammen."""
    # 1. Eine leere Modellausgabe und ein technischer Fehler. Die Messung von F fehlt noch.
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

    # 2. Beide zählen als Messung.
    ablauf.werte_messungen_aus(plan, tmp_path / "berichte")
    assert "Ausgewertete Messungen: 2 von 3." in capsys.readouterr().out

    # 3. Der Bericht ist vollständig. Ohne Messung gibt es kein Diagramm.
    # iterdir liefert die Einträge des Ordners.
    berichte = []
    for pfad in sorted((tmp_path / "berichte").iterdir()):
        berichte.append(pfad.name)
    assert berichte == ["auswertung.xlsx", "felder_G.png", "felder_I.png", "rangliste.png"]
