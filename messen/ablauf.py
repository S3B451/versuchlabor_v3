"""Befragt die Modelle und speichert jede Messung als JSON-Datei."""

import time
from dataclasses import asdict

import belegauswahl
import dateien
import messwerte
from messen import anfragebau, laufumgebung, ollama_aufruf, pdf_bilder


def messe_modelle(plan):
    """Misst je Modell und Variante alle noch offenen Belege."""
    # 1. Belege und Anfragen festlegen
    belege = belegauswahl.lege_belege_fest(plan)
    anfragen = anfragebau.erstelle_anfragen(plan)

    # 2. Einen Neustart nur unter denselben Bedingungen erlauben
    if dateien.bestimme_umgebungsdatei(plan).is_file():
        laufumgebung.pruefe_versuchsbedingungen(plan, anfragen)
    else:
        laufumgebung.speichere_umgebung(plan, anfragen)
    print(f"Der Lauf {plan.name} startet. Ausgewählte Belege: {len(belege)}.")

    # 3. Ein Modell nach dem anderen messen
    # with schließt die Verbindung am Ende des Blocks, auch wenn das Programm abbricht.
    with ollama_aufruf.oeffne_verbindung(plan) as verbindung:
        for modell in plan.modelle:
            messe_offene_belege(
                plan=plan, modell=modell, belege=belege, verbindung=verbindung, anfragen=anfragen
            )
    print(f"Der Messschritt für den Lauf {plan.name} ist abgeschlossen.")


def messe_offene_belege(plan, modell, belege, verbindung, anfragen):
    """Misst mit einem Modell alle Belege, zu denen noch eine Messdatei fehlt."""
    aufgewaermt = False
    # Erst alle Belege einer Variante messen, dann die nächste. So liest das Modell seltener
    # zweimal hintereinander dieselben Bilder und Ollama verwendet weniger aus dem Cache wieder.
    for variante in plan.varianten:
        anfrage = anfragen[f"{modell}/{variante}"]
        for beleg in belege:
            # 1. Jede vorhandene Messdatei überspringen, auch einen gespeicherten Fehler
            messdatei = dateien.bestimme_messdatei(
                plan=plan, modell=modell, beleg=beleg, variante=variante
            )
            if messdatei.exists():
                continue

            # 2. Das Modell vorab laden, damit die Ladezeit nicht in der ersten Messung steckt
            if not aufgewaermt:
                waerme_modell_auf(
                    plan=plan, modell=modell, beleg=beleg, verbindung=verbindung, anfrage=anfrage
                )
                aufgewaermt = True

            # 3. Jede Messung sofort speichern, damit sie bei einem Abbruch erhalten bleibt
            pdf = dateien.bestimme_pdf_datei(plan, beleg)
            messung = messe_beleg(plan=plan, pdf=pdf, verbindung=verbindung, anfrage=anfrage)
            # JSON kennt keine Dataclasses. asdict macht aus der Messung ein Dictionary.
            dateien.speichere_json(messdatei, asdict(messung))
            print(f"{modell}, {beleg}, Variante {variante}: {beschreibe_stand(messung)}")


def waerme_modell_auf(plan, modell, beleg, verbindung, anfrage):
    """Lädt das Modell mit einem anderen Beleg und meldet einen möglichen Fehler."""
    # 1. Einen synthetischen Beleg wählen, der nicht gleich danach gemessen wird
    aufwaermbeleg = "SYN-19"
    if beleg == aufwaermbeleg:
        aufwaermbeleg = "SYN-01"
    print(f"{modell} wird mit {aufwaermbeleg} aufgewärmt.")

    # 2. Wie bei einer Messung vorgehen. Die Antwort brauchen wir nicht.
    pdf = dateien.SYNTHETISCHE_BELEGE / f"{aufwaermbeleg}.pdf"
    aufwaermung = messe_beleg(plan=plan, pdf=pdf, verbindung=verbindung, anfrage=anfrage)

    # 3. Einen Fehler nur melden. Gemessen wird trotzdem.
    if aufwaermung.fehler is not None:
        print(
            f"{modell} ließ sich nicht aufwärmen. Die erste Messung kann länger dauern. "
            f"{aufwaermung.fehler}"
        )


def messe_beleg(plan, pdf, verbindung, anfrage) -> ollama_aufruf.Messung:
    """Misst einen Beleg vom Öffnen der PDF bis zur Antwort des Modells."""
    # 1. PDF in Bilder umwandeln und dabei die Uhr starten
    # perf_counter ist eine Stoppuhr. Sie läuft unabhängig von der Uhrzeit des Rechners.
    start = time.perf_counter()
    bilder = pdf_bilder.wandle_beleg_um(pdf, plan.aufloesung_dpi)
    pdf_sekunden = time.perf_counter() - start

    # 2. Modell befragen
    messung = ollama_aufruf.befrage_modell(verbindung, anfrage, bilder)
    bis_antwort_sekunden = time.perf_counter() - start

    # 3. Die selbst gemessenen Werte neben den Angaben von Ollama eintragen
    leistung = messung.leistung
    leistung.seiten = len(bilder)
    leistung.pdf_sekunden = pdf_sekunden
    leistung.bis_antwort_sekunden = bis_antwort_sekunden
    return messung


def beschreibe_stand(messung):
    if messung.stoppgrund == messwerte.TOKENLIMIT:
        return "Tokenlimit erreicht. Die Teilantwort bleibt zur Fehlersuche erhalten."
    if messung.fehler is not None:
        return f"Fehler gespeichert. {messung.fehler}"
    return "Antwort gespeichert."
