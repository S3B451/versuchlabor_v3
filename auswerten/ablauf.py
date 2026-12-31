"""Wertet die Messungen aus: laden, vergleichen, zählen, berichten."""

from dataclasses import dataclass
from decimal import Decimal

import pandas

import dateien
from auswerten import bericht, bewertung, laden, zaehlung


def werte_messungen_aus(plan, ordner):
    """Vergleicht die Messungen mit den Referenzwerten und schreibt den Bericht."""
    print(f"Die Auswertung für den Lauf {plan.name} startet.")

    # 1. Gespeicherte Messungen laden und veraltete Berichte entfernen
    messungen = laden.lade_messungen(plan)
    bericht.entferne_veraltete_berichte(plan, ordner, messungen)# puh einfach so? was bedeutet veraltet. das muss festgelegt weden
    if not messungen:
        print(f"Im Lauf {plan.name} gibt es keine lesbaren Messdateien und damit keinen Bericht.")
        if plan.messordner is None:
            print("Prüfe den Messordner und starte main.py mit eingeschaltetem Schritt 1.")
        else:
            print(f"Prüfe die Originaldateien im Archiv {plan.messordner}.")#was soll das?
        return

    # 2. Die Feldvergleiche aller Messungen in einer gemeinsamen Liste sammeln
    vergleiche = []
    for messung in messungen:
        vergleiche_der_messung = vergleiche_felder(messung)
        # extend fügt jedes einzelne Feld als eigenen Eintrag an.
        vergleiche.extend(vergleiche_der_messung)

    # 3. Treffer zählen und nur vollständige Läufe nach Leistung sortieren
    geplante_messungen = len(plan.modelle) * len(plan.belege) * len(plan.varianten)
    fehlende_messungen = geplante_messungen - len(messungen)
    lauf_vollstaendig = fehlende_messungen == 0
    if fehlende_messungen > 0:
        print(
            f"Im Lauf {plan.name} fehlen {fehlende_messungen} von {geplante_messungen} Messungen."
        )
        print("Der Zwischenstand zeigt die Varianten in der Reihenfolge des Plans.")
    # DataFrame ist eine Tabelle. Jeder Vergleich wird eine Zeile.
    tabelle = pandas.DataFrame(vergleiche)
    rangliste = zaehlung.erstelle_rangliste(plan, tabelle, lauf_vollstaendig)

    # 4. Ergebnisse speichern
    # mkdir legt den Ordner an, falls es ihn noch nicht gibt.
    ordner.mkdir(parents=True, exist_ok=True)
    bericht.schreibe_excel(
        pfad=ordner / "auswertung.xlsx",
        rangliste=rangliste,
        tabelle=tabelle,
        vollstaendig=lauf_vollstaendig,
    )
    bericht.zeichne_rangliste(ordner / "rangliste.png", rangliste, lauf_vollstaendig)
    # Eine Variante ohne Messungen hat noch keine Feldwerte für ein Diagramm.
    for variante in rangliste.index:
        # at liest einen einzelnen Tabellenwert über Zeilen- und Spaltennamen.
        if rangliste.at[variante, "gemessen"] == 0:
            continue
        bericht.zeichne_felder(
            pfad=ordner / f"felder_{variante}.png",
            tabelle=tabelle,
            variante=variante,
            geplante_belege=len(plan.belege),
        )

    # 5. Ergebnis melden
    print(f"Ausgewertete Messungen: {len(messungen)} von {geplante_messungen}.")
    # to_string zeigt alle Spalten. print allein würde breite Tabellen kürzen.
    # na_rep zeigt einen Strich, wenn die Quote oder die Dauer noch unbekannt ist.
    ausgabetext = rangliste.to_string(na_rep="–")
    print(ausgabetext)
    melde_messfehler(plan, messungen)
    print(f"Der Bericht liegt in {ordner}.")


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Feldvergleich:
    modell: str
    # Die Spalte beleg enthält den Belegnamen, zum Beispiel SYN-04.
    beleg: str
    variante: str
    feld: str
    soll: str | list[str] | None
    # object steht für jede Art von Wert. Ein Modell kann auch eine Zahl statt Text liefern.
    ist: object
    urteil: str
    ursache: str | None
    # "08.07.26" ist für "08.07.2026" richtig. Nur "08.07.2026" ist auch exakt.
    richtig: bool
    exakt: bool
    sekunden: float | None


def vergleiche_felder(messung):
    """Vergleicht die acht Felder eines Modellaufrufs mit den Referenzwerten des Belegs."""
    # 1. Antwort und Referenzwerte einmal je Messung lesen
    gelesene_antwort = bewertung.pruefe_messung(
        antwort=messung.antwort,
        fehler=messung.fehler,
        stoppgrund=messung.stoppgrund,
    )
    ausgabe = gelesene_antwort.ausgabe
    belegname = dateien.bestimme_belegname(messung.belegnummer)
    referenzwerte = laden.lade_referenzwerte(messung.belegnummer)

    # 2. Erst das Urteil fällen, dann die Werte für den Bericht übernehmen
    vergleiche = []
    for feld in bewertung.FELDER:
        soll = referenzwerte[feld]
        urteil = bewertung.beurteile_feld(feld, soll, ausgabe)
        richtig = urteil in bewertung.TREFFER
        # get liefert bei einem fehlenden Schlüssel und bei null jeweils None.
        # Ein exakter Treffer erfordert daher zusätzlich einen vorhandenen Schlüssel.
        ist = ausgabe.get(feld)
        exakt = feld in ausgabe and ist == soll

        # Ein Fehler der ganzen Antwort erklärt alle acht Felder. Bei einer lesbaren
        # Antwort kann dagegen nur der einzelne Schlüssel fehlen.
        ursache = gelesene_antwort.fehler
        if ursache is None and feld not in ausgabe:
            ursache = "Schlüssel fehlt"

        # Excel rundet lange Dezimalzahlen. Als Text bleiben alle Ziffern sichtbar.
        # Für das Urteil und den exakten Vergleich gilt der ursprüngliche Zahlenwert.
        if isinstance(ist, Decimal):
            ist_im_bericht = str(ist)
        else:
            ist_im_bericht = ist

        vergleich = Feldvergleich(
            modell=messung.modell,
            beleg=belegname,
            variante=messung.variante,
            feld=feld,
            soll=soll,
            ist=ist_im_bericht,
            urteil=urteil,
            ursache=ursache,
            richtig=richtig,
            exakt=exakt,
            sekunden=messung.sekunden,
        )
        vergleiche.append(vergleich)
    return vergleiche


def melde_messfehler(plan, messungen):
    """Erklärt, wie sich gespeicherte technische Fehler prüfen lassen."""
    for messung in messungen:
        if messung.fehler is None:
            continue
        belegname = dateien.bestimme_belegname(messung.belegnummer)
        print(f"{belegname}, {messung.modell}, Variante {messung.variante}: {messung.fehler}")
        if plan.messordner is None:
            print("Zum Wiederholen die Messdatei löschen und den Lauf erneut starten.")
        else:
            print("Der Fehler gehört zum Archiv. Die Originaldatei bleibt erhalten.")
