"""Lädt die gespeicherten Messungen und die Referenzwerte."""

from dataclasses import dataclass

import dateien
import messwerte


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
    leistung: messwerte.Leistung
    # None bedeutet: Im Modellkatalog stand dazu keine Angabe.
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

    # 2. Eine beschädigte Messdatei melden. Den Antworttext des Modells beurteilt bewertung.py.
    messinhalt = dateien.lade_messinhalt(messdatei)
    if messinhalt is None:
        print(f"Die Messdatei {messdatei} ist beschädigt. Sie zählt nicht.")
        print("Zum erneuten Messen die beschädigte Datei umbenennen und den Lauf starten.")
        return None

    # 3. Die Angaben aus dem Plan und der Messdatei zusammenführen
    # Es gilt das Kontextfenster beim Aufruf, auch wenn sich der Katalog später ändert.
    optionen = messinhalt["anfrage"]["options"]
    return GespeicherteMessung(
        modell=modell,
        beleg=beleg,
        variante=variante,
        antwort=messinhalt["antwort"],
        stoppgrund=messinhalt["stoppgrund"],
        fehler=messinhalt["fehler"],
        sekunden=messinhalt["sekunden"],
        leistung=lies_leistung(messinhalt["leistung"]),
        # get liefert None, wenn der Modellkatalog kein Kontextfenster vorgab.
        kontextfenster=optionen.get("num_ctx"),
    )


def lies_leistung(angaben):
    """Überträgt die gespeicherten Leistungswerte in die Dataclass."""
    return messwerte.Leistung(
        beginn=angaben["beginn"],
        ende=angaben["ende"],
        seiten=angaben["seiten"],
        aufwaermfehler=angaben["aufwaermfehler"],
        verbindungsversuche=angaben["verbindungsversuche"],
        pdf_sekunden=angaben["pdf_sekunden"],
        aufruf_sekunden=angaben["aufruf_sekunden"],
        bis_antwort_sekunden=angaben["bis_antwort_sekunden"],
        total_duration=angaben["total_duration"],
        load_duration=angaben["load_duration"],
        prompt_eval_duration=angaben["prompt_eval_duration"],
        eval_duration=angaben["eval_duration"],
        prompt_eval_count=angaben["prompt_eval_count"],
        eval_count=angaben["eval_count"],
        prompt_eval_cached_count=angaben["prompt_eval_cached_count"],
    )


def lade_referenzwerte(plan, beleg):
    """Lädt die richtigen Werte eines Belegs als Dictionary."""
    return dateien.lade_json(dateien.bestimme_referenzdatei(plan, beleg))
