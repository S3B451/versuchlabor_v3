"""Befragt die Modelle und speichert jede Messung als JSON-Datei."""

import time
from dataclasses import asdict

import ollama

import belegauswahl
import dateien
import messwerte
from messen import anfragebau, laufumgebung, ollama_aufruf, pdf_bilder


def messe_modelle(plan):
    """Misst je Modell und Variante alle noch offenen Belege."""
    # 1. Belege und Anfragen festlegen. Ein Neustart ist nur unter denselben Bedingungen erlaubt.
    belege = belegauswahl.lege_belege_fest(plan)
    anfragen = anfragebau.erstelle_anfragen(plan)
    if dateien.bestimme_umgebungsdatei(plan).is_file():
        laufumgebung.pruefe_versuchsbedingungen(plan, anfragen)
    else:
        laufumgebung.speichere_umgebung(plan, anfragen)
    print(f"Der Lauf {plan.name} startet. Ausgewählte Belege: {len(belege)}.")

    # 2. Alle Aufrufe nutzen dieselbe Verbindung. Ihr Aufbau dauert etwa eine Viertelsekunde.
    verbindung = ollama.Client(host=ollama_aufruf.ADRESSE, timeout=plan.zeitlimit_sekunden)

    # 3. Erst alle Belege einer Variante messen, dann die nächste. So liest das Modell seltener
    # zweimal hintereinander dieselben Bilder und Ollama verwendet weniger aus dem Cache wieder.
    for modell in plan.modelle:
        aufgewaermt = False
        for variante in plan.varianten:
            for beleg in belege:
                # Eine vorhandene Messdatei überspringen, auch einen gespeicherten Fehler
                messdatei = dateien.bestimme_messdatei(
                    plan=plan, modell=modell, beleg=beleg, variante=variante
                )
                if messdatei.exists():
                    continue

                # Das Modell vorab laden, damit die Ladezeit nicht in der ersten Messung steckt
                anfrage = anfragen[f"{modell}/{variante}"]
                if not aufgewaermt:
                    waerme_modell_auf(
                        plan=plan, verbindung=verbindung, beleg=beleg, anfrage=anfrage
                    )
                    aufgewaermt = True

                # Jede Messung sofort speichern, damit sie bei einem Abbruch erhalten bleibt
                pdf = dateien.bestimme_pdf_datei(plan, beleg)
                messung = messe_beleg(plan=plan, verbindung=verbindung, pdf=pdf, anfrage=anfrage)
                # JSON kennt keine Dataclasses. asdict macht aus der Messung ein Dictionary.
                dateien.speichere_json(messdatei, asdict(messung))
                print(f"{modell}, {beleg}, Variante {variante}: {beschreibe_stand(messung)}")

    print(f"Der Messschritt für den Lauf {plan.name} ist abgeschlossen.")


def waerme_modell_auf(plan, verbindung, beleg, anfrage):
    """Lädt das Modell mit einer anderen Rechnung und meldet einen möglichen Fehler."""
    # 1. Eine synthetische Rechnung wählen, die nicht gleich danach gemessen wird
    startrechnung = "SYN-19"
    if beleg == startrechnung:
        startrechnung = "SYN-01"
    print(f"{anfrage['model']} wird mit {startrechnung} aufgewärmt.")

    # 2. Wie bei einer Messung vorgehen. Die Antwort brauchen wir nicht.
    pdf = dateien.SYNTHETISCHE_BELEGE / f"{startrechnung}.pdf"
    aufwaermung = messe_beleg(plan=plan, verbindung=verbindung, pdf=pdf, anfrage=anfrage)

    # 3. Einen Fehler nur melden. Gemessen wird trotzdem.
    if aufwaermung.fehler is not None:
        print(
            "Das Aufwärmen ist fehlgeschlagen. Die erste Messung kann länger dauern. "
            f"{aufwaermung.fehler}"
        )


def messe_beleg(plan, verbindung, pdf, anfrage) -> ollama_aufruf.Messung:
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
