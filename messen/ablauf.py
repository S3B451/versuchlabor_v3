"""Befragt die Modelle und speichert jede Messung als JSON-Datei."""

import sys
import time
from dataclasses import asdict

import ollama

import belegauswahl
import dateien
from messen import anfragebau, ollama_aufruf, pdf_bilder

OLLAMA_ADRESSE = "http://127.0.0.1:11434"


def messe_modelle(plan):
    """Misst je Modell und Variante alle noch offenen Belege."""
    # 1. Belege und Anfragen festlegen. Ein Tippfehler im Plan fällt so vor dem Messen auf.
    belege = belegauswahl.lege_belege_fest(plan)
    anfragen = anfragebau.erstelle_anfragen(plan)
    print(f"Der Lauf {plan.name} startet. Ausgewählte Belege: {len(belege)}.")

    # 2. Ein Modell nach dem anderen messen
    # Alle Modelle teilen sich einen Client. with schließt ihn auch bei einem Fehler.
    with ollama.Client(host=OLLAMA_ADRESSE, timeout=plan.zeitlimit_sekunden) as verbindung:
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

            # 2. Vor dem ersten offenen Beleg je Modell einmal aufwärmen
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
            print(f"{modell}, {beleg}, Variante {variante}: Messung gespeichert.")


def waerme_modell_auf(plan, modell, beleg, verbindung, anfrage):
    """Wärmt das Modell mit einem anderen Beleg auf und stoppt den Lauf bei einem Fehler."""
    # 1. Einen synthetischen Beleg wählen, der nicht gleich danach gemessen wird
    aufwaermbeleg = "SYN-19"
    if beleg == aufwaermbeleg:
        aufwaermbeleg = "SYN-01"
    print(f"{modell} wird mit {aufwaermbeleg} aufgewärmt.")

    # 2. Den Aufwärmbeleg wie einen normalen Beleg verarbeiten, aber nichts speichern
    pdf = dateien.SYNTHETISCHE_BELEGE / f"{aufwaermbeleg}.pdf"
    aufwaermung = messe_beleg(plan=plan, pdf=pdf, verbindung=verbindung, anfrage=anfrage)

    # 3. Bei einem Abbruch bleibt der erste offene Beleg für den Neustart erhalten.
    if aufwaermung.fehler is not None:
        sys.exit(f"Aufwärmen von {modell} fehlgeschlagen. {aufwaermung.fehler}")


def messe_beleg(plan, pdf, verbindung, anfrage) -> ollama_aufruf.Messung:
    """Misst einen Beleg vom Öffnen der PDF bis zur Antwort des Modells."""
    # 1. Die Uhr vor der PDF-Umwandlung starten. Die Anfrage ohne Bilder steht schon bereit.
    # perf_counter ist eine Stoppuhr. Sie läuft unabhängig von der Uhrzeit des Rechners.
    start = time.perf_counter()
    bilder = pdf_bilder.wandle_beleg_um(pdf, plan.aufloesung_dpi)
    pdf_sekunden = time.perf_counter() - start

    # 2. Bis zur Antwort oder zum gespeicherten Fehler messen. Die JSON-Prüfung folgt später.
    messung = ollama_aufruf.befrage_modell(verbindung, anfrage, bilder)
    bis_antwort_sekunden = time.perf_counter() - start

    # 3. Die selbst gemessenen Werte neben den Angaben von Ollama eintragen
    leistung = messung.leistung
    leistung.seiten = len(bilder)
    leistung.pdf_sekunden = pdf_sekunden
    leistung.bis_antwort_sekunden = bis_antwort_sekunden
    return messung
