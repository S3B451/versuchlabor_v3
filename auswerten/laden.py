"""Lädt die gespeicherten Messungen und die Referenzwerte."""

import json
import sys
from dataclasses import dataclass

import dateien


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class GespeicherteMessung:
    # Diese drei Angaben stehen nicht in der Messdatei. Sie ergeben sich aus dem Plan.
    modell: str
    belegnummer: int
    variante: str
    # Entweder gibt es eine Antwort oder einen technischen Fehler. Das andere ist None.
    antwort: str | None
    stoppgrund: str | None
    fehler: str | None
    sekunden: float | None


def lade_messungen(plan):
    """Lädt die vorhandenen, lesbaren Messungen in der Reihenfolge des Plans."""
    messungen = []
    for modell in plan.modelle:
        for belegnummer in plan.belege:
            for variante in plan.varianten:
                messung = lade_messung(
                    plan=plan, modell=modell, belegnummer=belegnummer, variante=variante
                )
                if messung is not None:
                    messungen.append(messung)
    return messungen


def lade_messung(plan, modell, belegnummer, variante) -> GespeicherteMessung | None:
    """Lädt einen Modellaufruf. Auch ein gespeicherter Fehler ist eine Messung."""
    # 1. Nur abgeschlossene Dateien lesen
    messdatei = dateien.bestimme_messdatei(
        plan=plan, modell=modell, belegnummer=belegnummer, variante=variante
    )
    if not messdatei.exists():
        return None

    # 2. Nur die Messdatei prüfen. Den Antworttext des Modells beurteilt bewertung.py.
    try:
        messinhalt = dateien.lade_json(messdatei)
    except (json.JSONDecodeError, UnicodeDecodeError):
        messinhalt = None

    if not hat_messformat(messinhalt):
        print(f"Die Messdatei {messdatei} ist unlesbar oder falsch aufgebaut. Sie zählt nicht.")
        if plan.messordner is None:
            print("Zum erneuten Messen die beschädigte Datei umbenennen und den Lauf starten.")
        else:
            print("Prüfe das Original im Archiv. Das Labor ändert dort nichts.")
        return None

    # 3. Die Angaben aus dem Plan und der Messdatei zusammenführen
    # In älteren Messdateien fehlen leere Einträge ganz.
    antwort = messinhalt.get("antwort")
    fehler = messinhalt.get("fehler")
    sekunden = messinhalt.get("sekunden")
    return GespeicherteMessung(
        modell=modell,
        belegnummer=belegnummer,
        variante=variante,
        antwort=antwort,
        stoppgrund=lies_stoppgrund(messinhalt),
        fehler=fehler,
        sekunden=sekunden,
    )


def hat_messformat(messinhalt):
    """Prüft die gespeicherten Angaben eines Modellaufrufs."""
    # Auch null und [] sind gültiges JSON. Nur ein Objekt hat benannte Einträge.
    if not isinstance(messinhalt, dict):
        return False

    # 1. Stoppgrund und Dauer sind bei älteren Messungen manchmal unbekannt.
    stoppgrund = lies_stoppgrund(messinhalt)
    if stoppgrund is not None and not isinstance(stoppgrund, str):
        return False
    sekunden = messinhalt.get("sekunden")
    dauer_angegeben = sekunden is not None
    if dauer_angegeben and not ist_gueltige_dauer(sekunden):
        return False

    # 2. Genau einer der beiden Texte muss vorliegen. Auch ein leerer Antworttext zählt.
    antwort = messinhalt.get("antwort")
    fehler = messinhalt.get("fehler")
    if fehler is None:
        return isinstance(antwort, str)
    return antwort is None and isinstance(fehler, str)


def lies_stoppgrund(messinhalt) -> str | None:
    """Liest den Stoppgrund unter seinem heutigen oder früheren Namen."""
    if "stoppgrund" in messinhalt:
        return messinhalt["stoppgrund"]
    # Das Archiv nennt das Feld done_reason. Fehlt es ganz, liefert get den Wert None.
    return messinhalt.get("done_reason")


def ist_gueltige_dauer(sekunden):
    """Prüft, ob die angegebene Dauer als nichtnegative Zahl in die Zeitspalte passt."""
    # Python behandelt True und False auch als ganze Zahlen. Als Dauer wären sie irreführend.
    if isinstance(sekunden, bool):
        return False
    # isinstance akzeptiert hier beide Zahlenarten, etwa 2 Sekunden oder 2.5 Sekunden.
    if not isinstance(sekunden, (int, float)):
        return False

    # sys.float_info.max ist die größte endliche Gleitkommazahl.
    # Damit scheiden auch unendliche Werte und NaN (eine undefinierte Zahl) aus.
    return 0 <= sekunden <= sys.float_info.max


def lade_referenzwerte(belegnummer):
    """Lädt die richtigen Werte eines Belegs als Dictionary."""
    belegname = dateien.bestimme_belegname(belegnummer)
    return dateien.lade_json(dateien.BELEGE / f"{belegname}.json")
