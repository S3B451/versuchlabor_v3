"""Vergleicht die Modellantworten mit den Referenzwerten und erstellt den Bericht."""

from dataclasses import dataclass

import pandas

import belegauswahl
from auswerten import bericht, bewertung, laden, zaehlung, zeiten


def werte_messungen_aus(plan, ordner):
    """Vergleicht die Messungen mit den Referenzwerten und schreibt den Bericht."""
    print(f"Die Auswertung für den Lauf {plan.name} startet.")

    # 1. Gespeicherte Messungen laden
    belege = belegauswahl.lade_auswahl(plan)
    messungen = laden.lade_messungen(plan, belege)
    if not messungen:
        print(f"Im Lauf {plan.name} gibt es noch keine Messungen und damit keinen Bericht.")
        print("Starte main.py mit eingeschaltetem Schritt 1.")
        return

    # 2. Dieselbe Antwortprüfung für acht Feldvergleiche und eine Zeitzeile verwenden
    vergleiche = []
    messzeiten = []
    for messung in messungen:
        gelesene_antwort = bewertung.pruefe_messung(messung.antwort, messung.fehler)
        vergleiche_der_messung = vergleiche_felder(plan, messung, gelesene_antwort)
        # extend fügt jedes einzelne Feld als eigenen Eintrag an.
        vergleiche.extend(vergleiche_der_messung)
        messzeit = zeiten.erstelle_messzeit(messung, gelesene_antwort)
        messzeiten.append(messzeit)

    # 3. Die acht Feldurteile zu einer Zeile je Messung zusammenfassen
    feldtabelle = pandas.DataFrame(vergleiche)
    je_beleg = zaehlung.zaehle_je_beleg(feldtabelle)
    qualitaetsuebersicht = zaehlung.erstelle_uebersicht(je_beleg, geplant=len(belege))
    zeittabelle = pandas.DataFrame(messzeiten)
    zeituebersicht = zeiten.erstelle_uebersicht(zeittabelle)

    # merge verbindet Zeiten und Treffer. one_to_one prüft, dass jede Messung eindeutig ist.
    je_messung = zeittabelle.merge(je_beleg, on=zaehlung.MESSUNG, validate="one_to_one")

    # 4. Ergebnisse speichern
    # mkdir legt den Ordner an, falls es ihn noch nicht gibt.
    ordner.mkdir(parents=True, exist_ok=True)
    bericht.schreibe_excel(
        pfad=ordner / "auswertung.xlsx",
        feldtabelle=feldtabelle,
        je_messung=je_messung,
        qualitaetsuebersicht=qualitaetsuebersicht,
        zeituebersicht=zeituebersicht,
    )

    # 5. Ergebnis melden
    geplante_messungen = len(plan.modelle) * len(plan.varianten) * len(belege)
    print(f"Ausgewertete Messungen: {len(messungen)} von {geplante_messungen}.")
    if len(messungen) < geplante_messungen:
        print(f"Im Lauf {plan.name} fehlen noch Messungen. Die Kennzahlen sind vorläufig.")
    # to_string zeigt alle Spalten. print allein würde breite Tabellen kürzen.
    ausgabetext = qualitaetsuebersicht.to_string(index=False)
    print(ausgabetext)
    melde_messfehler(messungen)
    print(f"Der Bericht liegt in {ordner}.")


# @dataclass bündelt die Angaben für eine Zeile im Blatt „Alle Werte“.
@dataclass
class Feldvergleich:
    versuch: str
    modell: str
    variante: str
    beleg: str
    feld: str
    soll: str | list[str] | None
    # object steht für jede Art von Wert. Ein Modell kann auch eine Zahl statt Text liefern.
    ist: object
    urteil: str
    ursache: str | None
    # "08.07.26" ist für "08.07.2026" richtig. Nur "08.07.2026" ist auch exakt.
    richtig: bool
    exakt: bool


def vergleiche_felder(plan, messung, gelesene_antwort):
    """Vergleicht die acht Felder eines Modellaufrufs mit den Referenzwerten des Belegs."""
    # 1. Referenzwerte einmal je Messung lesen
    referenzwerte = laden.lade_referenzwerte(plan, messung.beleg)

    # 2. Erst das Urteil fällen, dann die Werte für den Bericht übernehmen
    ausgabe = gelesene_antwort.ausgabe
    vergleiche = []
    for feld in bewertung.FELDER:
        soll = referenzwerte[feld]
        urteil = bewertung.beurteile_feld(feld, soll, ausgabe)
        richtig = urteil in bewertung.TREFFER
        # get liefert bei einem fehlenden Schlüssel und bei null jeweils None.
        # Ein exakter Treffer erfordert daher zusätzlich einen vorhandenen Schlüssel.
        ist = ausgabe.get(feld)
        exakt = feld in ausgabe and ist == soll

        vergleich = Feldvergleich(
            versuch=messung.versuch,
            modell=messung.modell,
            variante=messung.variante,
            beleg=messung.beleg,
            feld=feld,
            soll=soll,
            ist=ist,
            urteil=urteil,
            ursache=gelesene_antwort.fehler,
            richtig=richtig,
            exakt=exakt,
        )
        vergleiche.append(vergleich)
    return vergleiche


def melde_messfehler(messungen):
    """Nennt gespeicherte technische Fehler und erklärt, wie sich die Messung wiederholen lässt."""
    for messung in messungen:
        if messung.fehler is None:
            continue
        print(f"{messung.beleg}, {messung.modell}, Variante {messung.variante}: {messung.fehler}")
        print("Zum Wiederholen die Messdatei löschen und den Lauf erneut starten.")
