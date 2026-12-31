"""Prüft, ob Zeiten und Speicherwerte richtig geladen und ausgewertet werden."""

from dataclasses import replace

import dateien
import versuchsplan
from auswerten import bewertung, grafikspeicher, laden, zeiten
from tests import testhilfen


# pytest erkennt tmp_path und monkeypatch am Namen und übergibt sie selbst.
# tmp_path ist ein leerer Testordner. monkeypatch ersetzt Werte bis zum Ende des Tests.
def test_leistungswerte(tmp_path, monkeypatch):
    """Prüft, dass alle Werte einer Messung das Speichern und Laden unverändert überstehen."""
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    messung = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    messung.leistung.aufwaermfehler = "Timeout"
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
    assert ungestoert.cache == "ohne"

    # 2. Jede dieser sechs Störungen schließt einen Aufruf aus.
    timeout = testhilfen.erstelle_testmessung(None)
    timeout.fehler = "Timeout"
    timeout.leistung.prompt_eval_cached_count = None
    tokenlimit = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    tokenlimit.stoppgrund = "length"
    tokenlimit.leistung.prompt_eval_cached_count = 5
    ungueltiges_json = testhilfen.erstelle_testmessung("[")
    fehlende_schluessel = testhilfen.erstelle_testmessung("{}")
    mit_wartezeit = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    mit_wartezeit.leistung.verbindungsversuche = 2
    schlecht_aufgewaermt = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT)
    schlecht_aufgewaermt.leistung.aufwaermfehler = "Timeout"

    messzeiten = [ungestoert]
    for messung in [
        timeout,
        tokenlimit,
        ungueltiges_json,
        fehlende_schluessel,
        mit_wartezeit,
        schlecht_aufgewaermt,
    ]:
        # Die auffällige Dauer würde den Median verändern, wenn der Aufruf doch zählte.
        messung.leistung.bis_antwort_sekunden = 90
        messzeit = erstelle_testzeit(messung)
        assert not messzeit.regulaer, messung
        messzeiten.append(messzeit)

    # 3. Die Übersicht nennt alle sieben Aufrufe. Die Zeiten stammen nur vom ungestörten.
    zeitbericht = zeiten.erstelle_zeitbericht(messzeiten)
    assert len(zeitbericht.messzeiten) == 7
    # set_index erlaubt die Auswahl einer Zeile über ihre Seitenklasse.
    je_klasse = zeitbericht.uebersicht.set_index("seitenklasse")
    gesamt = je_klasse.loc["Gesamt"]
    assert gesamt["anzahl"] == 7
    assert gesamt["regulaer"] == 1
    assert gesamt["fehlschlaege"] == 3
    assert gesamt["schluessel_fehlen"] == 1
    assert gesamt["mit_wartezeit"] == 1
    assert gesamt["aufwaermen_fehlgeschlagen"] == 1
    assert gesamt["bis_antwort_median_sekunden"] == 2
    assert gesamt["mit_cache"] == 1
    assert gesamt["cache_unbekannt"] == 1
    assert gesamt["ohne_spitze"] == 7


def erstelle_testzeit(messung) -> zeiten.Messzeit:
    """Prüft die Antwort und erstellt die Zeitzeile wie bei einer echten Auswertung."""
    gelesene_antwort = bewertung.pruefe_messung(
        antwort=messung.antwort, fehler=messung.fehler, stoppgrund=messung.stoppgrund
    )
    ohne_gpu = grafikspeicher.Speicherbelegung(grundlast_mib=None, spitze_mib=None)
    return zeiten.erstelle_messzeit(messung, gelesene_antwort, ohne_gpu)


def test_gpu_werte(tmp_path, monkeypatch):
    """Prüft, welche Proben des Grafikspeichers zu einem Aufruf gehören."""
    monkeypatch.setattr(dateien, "LAEUFE", tmp_path)
    plan = versuchsplan.funktionstest
    leistung = testhilfen.erstelle_testmessung(testhilfen.VOLLSTAENDIGE_ANTWORT).leistung

    # 1. Ohne Aufzeichnung bleiben beide Werte offen.
    ohne_proben = grafikspeicher.lade_proben(plan)
    belegung = grafikspeicher.bestimme_speicherbelegung(ohne_proben, leistung)
    assert belegung.grundlast_mib is None
    assert belegung.spitze_mib is None

    # 2. Der Aufruf dauert von 12:00:00 bis 12:00:02. Von den beiden Proben davor zeigt die
    # spätere die Grundlast. Die letzte Probe liegt knapp hinter dem Aufruf und zählt nicht.
    ordner = dateien.bestimme_laufordner(plan)
    ordner.mkdir()
    (ordner / "gpu_test.csv").write_text(
        "2026/12/31 11:59:59.800, 100, 8192\n"
        "2026/12/31 11:59:59.900, 200, 8192\n"
        "2026/12/31 12:00:00.000, 500, 8192\n"
        "2026/12/31 12:00:02.000, 800, 8192\n"
        "2026/12/31 12:00:02.001, 900, 8192\n",
        encoding="utf-8",
    )
    proben = grafikspeicher.lade_proben(plan)
    belegung = grafikspeicher.bestimme_speicherbelegung(proben, leistung)
    assert belegung.grundlast_mib == 200
    assert belegung.spitze_mib == 800
