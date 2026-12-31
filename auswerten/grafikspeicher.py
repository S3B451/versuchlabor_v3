"""Liest die Aufzeichnungen von grafikspeicher.ps1 und ordnet sie den Modellaufrufen zu."""

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas

import dateien

# Bei 100 ms Sollabstand gilt eine Probe nach drei Intervallen als veraltet.
MAXIMALES_PROBENALTER = timedelta(milliseconds=300)


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Speicherbelegung:
    # None bedeutet: Zu diesem Zeitpunkt gibt es keine Probe.
    grundlast_mib: int | None
    spitze_mib: int | None


def lade_proben(plan) -> pandas.DataFrame:
    """Lädt die Proben aller Aufzeichnungen eines Laufs in zeitlicher Reihenfolge."""
    aufzeichnungen = []
    # glob findet alle passenden Dateinamen. Das * steht für beliebige Zeichen.
    for pfad in dateien.bestimme_laufordner(plan).glob("gpu_*.csv"):
        aufzeichnung = pandas.read_csv(
            pfad,
            names=["zeit", "belegt", "kapazitaet"],
            skipinitialspace=True,
            on_bad_lines="warn",
        )
        aufzeichnungen.append(aufzeichnung)
    if not aufzeichnungen:
        return pandas.DataFrame()

    # concat hängt die Aufzeichnungen untereinander.
    proben = pandas.concat(aufzeichnungen, ignore_index=True)
    # Nach Strg+C kann die letzte Zeile einer Datei unvollständig sein.
    # coerce markiert unlesbare Werte als fehlend. dropna entfernt die betroffenen Zeilen.
    proben["zeit"] = pandas.to_datetime(
        proben["zeit"], format="%Y/%m/%d %H:%M:%S.%f", errors="coerce"
    )
    proben["belegt"] = pandas.to_numeric(proben["belegt"], errors="coerce")
    lesbare_proben = proben.dropna()
    return lesbare_proben.sort_values("zeit")


def bestimme_speicherbelegung(proben, leistung) -> Speicherbelegung:
    """Sucht die Belegung kurz vor einem Aufruf und den höchsten Wert während des Aufrufs."""
    if proben.empty:
        return Speicherbelegung(grundlast_mib=None, spitze_mib=None)

    # 1. Beginn und Ende des Aufrufs lesen
    # fromisoformat macht aus dem Text einen Zeitpunkt. nvidia-smi schreibt die Ortszeit ohne
    # Zeitzone. Für den Vergleich lassen wir die Zeitzone deshalb auch hier weg.
    beginn = datetime.fromisoformat(leistung.beginn).replace(tzinfo=None)
    ende = datetime.fromisoformat(leistung.ende).replace(tzinfo=None)

    # 2. Die Stellen beider Zeitpunkte in der sortierten Aufzeichnung suchen
    # searchsorted springt gezielt zur Stelle, statt alle Zeilen zu vergleichen. Bei Tausenden
    # Aufrufen spart das Minuten. position_beginn ist die erste Probe ab dem Beginn.
    zeitpunkte = proben["zeit"]
    position_beginn = zeitpunkte.searchsorted(beginn)
    # Mit side="right" zählt eine Probe genau zum Ende noch zum Aufruf.
    position_ende = zeitpunkte.searchsorted(ende, side="right")

    # 3. Die letzte Probe vor dem Beginn zeigt die Grundlast
    grundlast = None
    if position_beginn > 0:
        # iloc greift über die Position auf eine Zeile zu.
        letzte_probe = proben.iloc[position_beginn - 1]
        if beginn - letzte_probe["zeit"] <= MAXIMALES_PROBENALTER:
            grundlast = letzte_probe["belegt"]

    # 4. Der höchste Wert während des Aufrufs ist die Spitze
    # Der Doppelpunkt wählt alle Zeilen ab position_beginn bis vor position_ende.
    spitze = None
    waehrend_aufruf = proben.iloc[position_beginn:position_ende]
    if not waehrend_aufruf.empty:
        spitze = waehrend_aufruf["belegt"].max()

    return Speicherbelegung(grundlast_mib=grundlast, spitze_mib=spitze)
