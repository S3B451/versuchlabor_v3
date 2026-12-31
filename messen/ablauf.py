"""Befragt die Modelle und speichert jede Messung als JSON-Datei."""

import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import belegauswahl
import dateien
import messwerte
from messen import anfragebau, laufumgebung, ollama_aufruf, pdf_bilder


def messe_modelle(plan):
    """Misst je Modell und Variante alle noch offenen Belege."""
    # Ein eigener Messordner verweist auf Originaldaten. Auch Lücken bleiben dort unangetastet.
    if plan.messordner is not None:
        print(f"Das Archiv {plan.name} wird nur ausgewertet.")
        return

    belege = belegauswahl.lege_belege_fest(plan)
    anfragen = anfragebau.erstelle_anfragen(plan)
    laufumgebung.pruefe_versuchsbedingungen(plan, belege, anfragen)
    print(f"Der Lauf {plan.name} startet. Ausgewählte Belege: {len(belege)}.")

    for modell in plan.modelle:
        # 1. Messungen suchen, zu denen noch keine Datei vorliegt
        offene_messungen = suche_offene_messungen(
            plan=plan, modell=modell, belege=belege, anfragen=anfragen
        )
        if not offene_messungen:
            continue

        # 2. Modell vorab laden, damit die Ladezeit nicht in der ersten Messung steckt
        aufwaermfehler = waerme_modell_auf(plan, offene_messungen[0])

        # 3. Festhalten, womit gemessen wird. Ein inzwischen aktualisiertes Modell stoppt den Lauf.
        # Erst das geladene Modell steht mit seinem Speicherbedarf in Ollamas Prozessliste.
        laufumgebung.speichere_umgebung(plan, modell)

        # 4. Jede Messung sofort speichern, damit sie bei einem Abbruch erhalten bleibt
        for offene_messung in offene_messungen:
            messung = messe_beleg(plan, offene_messung, aufwaermfehler)
            # JSON kennt keine Dataclasses. asdict macht aus der Messung ein Dictionary.
            dateien.speichere_json(offene_messung.messdatei, asdict(messung))
            print(
                f"{modell}, {offene_messung.beleg}, Variante {offene_messung.variante}: "
                f"{beschreibe_stand(messung)}"
            )
            # Der Fehler betrifft nur die erste Messung nach dem Aufwärmen.
            aufwaermfehler = None

    print(f"Der Messschritt für den Lauf {plan.name} ist abgeschlossen.")


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class OffeneMessung:
    modell: str
    beleg: str
    variante: str
    anfrage: dict
    messdatei: Path


def suche_offene_messungen(plan, modell, belege, anfragen):
    """Listet die Messungen eines Modells auf, zu denen es noch keine Messdatei gibt."""
    offene_messungen = []
    # Erst alle Belege einer Variante, dann die nächste. So liest das Modell seltener zweimal
    # hintereinander dieselben Bilder und Ollama verwendet weniger aus dem Cache wieder.
    for variante in plan.varianten:
        for beleg in belege:
            messdatei = dateien.bestimme_messdatei(
                plan=plan, modell=modell, beleg=beleg, variante=variante
            )
            # Beim Neustart überspringen wir jede vorhandene Messdatei.
            # Das gilt auch für gespeicherte Fehler.
            if messdatei.exists():
                continue
            offene_messung = OffeneMessung(
                modell=modell,
                beleg=beleg,
                variante=variante,
                anfrage=anfragen[(modell, variante)],
                messdatei=messdatei,
            )
            offene_messungen.append(offene_messung)
    return offene_messungen


def waerme_modell_auf(plan, erste_messung) -> str | None:
    """Lädt das Modell mit einer anderen Rechnung und meldet einen möglichen Fehler."""
    # 1. Eine synthetische Rechnung wählen, die nicht gleich danach gemessen wird
    startrechnung = "SYN-19"
    if erste_messung.beleg == startrechnung:
        startrechnung = "SYN-01"
    modell = erste_messung.modell
    print(f"{modell} wird mit {startrechnung} aufgewärmt.")

    # 2. Das Modell wie bei einer Messung befragen. Die Antwort brauchen wir nicht.
    pdf = dateien.SYNTHETISCHE_BELEGE / f"{startrechnung}.pdf"
    bilder = pdf_bilder.wandle_beleg_um(pdf, plan.aufloesung_dpi)
    aufwaermung = ollama_aufruf.befrage_modell(plan, erste_messung.anfrage, bilder)

    # 3. Einen Fehler melden und für die erste Messung zurückgeben
    fehler = aufwaermung.fehler
    if aufwaermung.stoppgrund == messwerte.TOKENLIMIT:
        fehler = "Tokenlimit erreicht"
    if fehler is not None:
        print(f"{modell} – Aufwärmen fehlgeschlagen. Die erste Messung wird markiert. {fehler}")
    return fehler


def messe_beleg(plan, offene_messung, aufwaermfehler) -> ollama_aufruf.Messung:
    """Misst einen Beleg vom Öffnen der PDF bis zur Antwort des Modells."""
    # 1. PDF in Bilder umwandeln und dabei beide Uhren starten
    pdf = dateien.bestimme_pdf_datei(plan, offene_messung.beleg)
    # Über die Uhrzeit finden wir später die passenden GPU-Proben. astimezone ergänzt die Zeitzone.
    beginn = datetime.now().astimezone()
    # perf_counter ist eine Stoppuhr. Nur sie misst die Dauer.
    start = time.perf_counter()
    bilder = pdf_bilder.wandle_beleg_um(pdf, plan.aufloesung_dpi)
    pdf_sekunden = time.perf_counter() - start

    # 2. Modell befragen
    messung = ollama_aufruf.befrage_modell(plan, offene_messung.anfrage, bilder)
    bis_antwort_sekunden = time.perf_counter() - start
    ende = datetime.now().astimezone()

    # 3. Die selbst gemessenen Werte neben den Angaben von Ollama eintragen
    leistung = messung.leistung
    # isoformat schreibt Datum, Uhrzeit und den Abstand zur Weltzeit in einen Text.
    leistung.beginn = beginn.isoformat()
    leistung.ende = ende.isoformat()
    leistung.seiten = len(bilder)
    leistung.aufwaermfehler = aufwaermfehler
    leistung.pdf_sekunden = pdf_sekunden
    leistung.bis_antwort_sekunden = bis_antwort_sekunden
    return messung


def beschreibe_stand(messung):
    if messung.stoppgrund == messwerte.TOKENLIMIT:
        return "Tokenlimit erreicht. Die Teilantwort bleibt zur Fehlersuche erhalten."
    if messung.fehler is not None:
        return f"Fehler gespeichert. {messung.fehler}"
    return "Antwort gespeichert."
