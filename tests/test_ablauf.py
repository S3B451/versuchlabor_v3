"""Prüft den Neustart eines Laufs und eine vollständige Auswertung."""

from dataclasses import replace

import pytest

import dateien
import versuchsplan
from auswerten import ablauf
from messen import anfragebau, laufumgebung, ollama_aufruf
from tests import testhilfen


# pytest erkennt tmp_path, monkeypatch und capsys am Namen und übergibt sie selbst.
# tmp_path ist ein leerer Testordner. monkeypatch ersetzt Werte bis zum Ende des Tests.
# capsys sammelt alles, was print ausgibt.
def test_versuchsbedingungen(tmp_path, monkeypatch, capsys):
    """Prüft, dass ein Lauf nur unter unveränderten Bedingungen weitergeht."""
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    plan = versuchsplan.funktionstest

    # 1. Beim ersten Start gibt es nichts zu vergleichen. Ein Abbruch ließe den Test scheitern.
    vergleiche_bedingungen(plan)

    # 2. Ein begonnener Lauf mit einer Messung darf unverändert weitergehen.
    umgebung = {
        "aufloesung_dpi": plan.aufloesung_dpi,
        "zeitlimit_sekunden": plan.zeitlimit_sekunden,
    }
    dateien.speichere_json(dateien.bestimme_umgebungsdatei(plan), umgebung)
    messdatei = dateien.bestimme_messdatei(
        plan=plan, modell="qwen3.5", beleg="SYN-01", variante="G"
    )
    messinhalt = {"anfrage": anfragebau.erstelle_anfrage("qwen3.5", "G")}
    dateien.speichere_json(messdatei, messinhalt)
    vergleiche_bedingungen(plan)

    # 3. Auflösung und Zeitlimit müssen gleich bleiben.
    # raises besteht nur, wenn der Block mit dem genannten Fehler endet. sys.exit löst
    # SystemExit aus. readouterr liefert die Meldungen seit dem letzten Aufruf.
    with pytest.raises(SystemExit):
        vergleiche_bedingungen(replace(plan, aufloesung_dpi=300))
    assert "jetzt 300 DPI" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        vergleiche_bedingungen(replace(plan, zeitlimit_sekunden=60))
    assert "jetzt 60 s" in capsys.readouterr().out

    # 4. Ein geänderter Prompt stoppt den Lauf, eine beschädigte Messdatei nicht.
    messinhalt["anfrage"] = "Anfrage mit altem Prompt"
    dateien.speichere_json(messdatei, messinhalt)
    with pytest.raises(SystemExit):
        vergleiche_bedingungen(plan)
    assert "qwen3.5, Variante G" in capsys.readouterr().out
    messdatei.write_text("{", encoding="utf-8")
    vergleiche_bedingungen(plan)


def vergleiche_bedingungen(plan):
    """Vergleicht den Plan mit dem begonnenen Lauf, wie es messe_modelle beim Start tut."""
    anfragen = anfragebau.erstelle_anfragen(plan)
    laufumgebung.pruefe_versuchsbedingungen(plan, ["SYN-01"], anfragen)


def test_modellwechsel(tmp_path, monkeypatch):
    """Prüft, dass ein bei Ollama aktualisiertes Modell den Lauf stoppt."""
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    plan = versuchsplan.funktionstest
    modellangaben = {"digest": "alt", "size": 1, "size_vram": 1}
    umgebung = {"modelle": {"qwen3.5": modellangaben}}
    dateien.speichere_json(dateien.bestimme_umgebungsdatei(plan), umgebung)

    # Statt Ollama zu fragen, liefert die ersetzte Funktion unsere Modellangaben.
    # lambda ist eine Funktion in einer Zeile. Der Modellname wird hier nicht gebraucht.
    monkeypatch.setattr(ollama_aufruf, "lies_modellangaben", lambda ollama_name: modellangaben)
    laufumgebung.speichere_umgebung(plan, "qwen3.5")

    # Nach einem Update ist der Digest ein anderer.
    modellangaben["digest"] = "neu"
    # match sucht den Text in der Fehlermeldung.
    with pytest.raises(SystemExit, match="aktualisiert"):
        laufumgebung.speichere_umgebung(plan, "qwen3.5")


def test_auswertung(tmp_path, monkeypatch, capsys):
    """Wertet einen kleinen Lauf aus, vom Laden bis zu Excel und Diagrammen."""
    # 1. Eine leere Modellausgabe, ein technischer Fehler und eine beschädigte Messdatei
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
    beschaedigte_datei = dateien.bestimme_messdatei(
        plan=plan, modell="testmodell", beleg="SYN-01", variante="F"
    )
    beschaedigte_datei.parent.mkdir(parents=True)
    beschaedigte_datei.write_text("{", encoding="utf-8")

    # 2. Die ersten beiden zählen als Messung. Die beschädigte Datei wird gemeldet.
    ablauf.werte_messungen_aus(plan, tmp_path / "berichte")
    meldungen = capsys.readouterr().out
    assert "Ausgewertete Messungen: 2 von 3." in meldungen
    assert str(beschaedigte_datei) in meldungen

    # 3. Der Bericht ist vollständig. Ohne lesbare Messung gibt es kein Diagramm.
    berichte = []
    for pfad in sorted((tmp_path / "berichte").iterdir()):
        berichte.append(pfad.name)
    assert berichte == ["auswertung.xlsx", "felder_G.png", "felder_I.png", "rangliste.png"]
