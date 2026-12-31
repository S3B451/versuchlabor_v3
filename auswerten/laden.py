"""Lädt die gespeicherten Messungen und die Referenzwerte."""

import sys
from dataclasses import dataclass

import dateien
import messwerte

# Ohne diese Angaben lässt sich ein Aufruf zeitlich nicht auswerten.
PFLICHTANGABEN = ["beginn", "ende", "seiten", "verbindungsversuche", "bis_antwort_sekunden"]


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class GespeicherteMessung:
    # Diese drei Angaben stehen nicht in der Messdatei. Sie ergeben sich aus dem Plan.
    modell: str
    beleg: str
    variante: str
    # Entweder gibt es eine Antwort oder einen technischen Fehler. Das andere ist None.
    antwort: str | None
    stoppgrund: str | None
    fehler: str | None
    sekunden: float | None
    # None bedeutet: Die Angaben fehlen, zum Beispiel im Archiv.
    leistung: messwerte.Leistung | None
    kontextfenster: int | None


def lade_messungen(plan, belege):
    """Lädt die vorhandenen, lesbaren Messungen in der Reihenfolge des Plans."""
    messungen = []
    for modell in plan.modelle:
        for beleg in belege:
            for variante in plan.varianten:
                messung = lade_messung(plan=plan, modell=modell, beleg=beleg, variante=variante)
                if messung is not None:
                    messungen.append(messung)
    return messungen


def lade_messung(plan, modell, beleg, variante) -> GespeicherteMessung | None:
    """Lädt einen Modellaufruf. Auch ein gespeicherter Fehler ist eine Messung."""
    # 1. Nur abgeschlossene Dateien lesen
    messdatei = dateien.bestimme_messdatei(
        plan=plan, modell=modell, beleg=beleg, variante=variante
    )
    if not messdatei.exists():
        return None

    # 2. Nur die Messdatei prüfen. Den Antworttext des Modells beurteilt bewertung.py.
    messinhalt = dateien.lade_messinhalt(messdatei)
    if messinhalt is None or not hat_messformat(messinhalt):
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
    # Es gilt das Kontextfenster beim Aufruf, auch wenn sich der Katalog später ändert.
    # Das Archiv enthält keine Anfrage. Dann liefert get ein leeres Dictionary.
    anfrage = messinhalt.get("anfrage", {})
    optionen = anfrage.get("options", {})
    return GespeicherteMessung(
        modell=modell,
        beleg=beleg,
        variante=variante,
        antwort=antwort,
        stoppgrund=lies_stoppgrund(messinhalt),
        fehler=fehler,
        sekunden=sekunden,
        leistung=lies_leistung(messinhalt.get("leistung")),
        kontextfenster=optionen.get("num_ctx"),
    )


def lies_leistung(angaben) -> messwerte.Leistung | None:
    """Liest die Leistungswerte. Fehlt eine Pflichtangabe, zählt nur die Antwort des Modells."""
    # Im Archiv ist angaben None. Nur ein Dictionary kann Leistungswerte enthalten.
    if not isinstance(angaben, dict):
        return None
    for name in PFLICHTANGABEN:
        if angaben.get(name) is None:
            return None

    # Ein später ergänzter Messwert fehlt in älteren Dateien. get liefert dann None.
    return messwerte.Leistung(
        beginn=angaben["beginn"],
        ende=angaben["ende"],
        seiten=angaben["seiten"],
        aufwaermfehler=angaben.get("aufwaermfehler"),
        verbindungsversuche=angaben["verbindungsversuche"],
        pdf_sekunden=angaben.get("pdf_sekunden"),
        aufruf_sekunden=angaben.get("aufruf_sekunden"),
        bis_antwort_sekunden=angaben["bis_antwort_sekunden"],
        total_duration=angaben.get("total_duration"),
        load_duration=angaben.get("load_duration"),
        prompt_eval_duration=angaben.get("prompt_eval_duration"),
        eval_duration=angaben.get("eval_duration"),
        prompt_eval_count=angaben.get("prompt_eval_count"),
        eval_count=angaben.get("eval_count"),
        prompt_eval_cached_count=angaben.get("prompt_eval_cached_count"),
    )


def hat_messformat(messinhalt):
    """Prüft die gespeicherten Angaben eines Modellaufrufs."""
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


def lade_referenzwerte(plan, beleg):
    """Lädt die richtigen Werte eines Belegs als Dictionary."""
    return dateien.lade_json(dateien.bestimme_referenzdatei(plan, beleg))
