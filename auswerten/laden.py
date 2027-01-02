"""Lädt die gespeicherten Messungen und die Referenzwerte."""

from dataclasses import dataclass

import dateien
import messwerte


# @dataclass verbindet die Angaben der Messdatei mit ihrer Zuordnung im Versuch.
@dataclass
class GespeicherteMessung:
    versuch: str
    modell: str
    variante: str
    beleg: str
    # Entweder gibt es eine Antwort oder einen technischen Fehler. Das andere ist None.
    antwort: str | None
    fehler: str | None
    leistung: messwerte.Leistung
    # None bedeutet: Im Modellkatalog stand dazu keine Angabe.
    kontextfenster: int | None


def lade_messungen(plan, belege):
    """Lädt vorhandene Messungen in der Reihenfolge Modell, Beleg, Variante."""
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
    messdatei = dateien.bestimme_messdatei(
        plan=plan, modell=modell, beleg=beleg, variante=variante
    )
    if not messdatei.exists():
        return None

    messinhalt = dateien.lade_json(messdatei)
    # Es gilt das Kontextfenster beim Aufruf, auch wenn sich der Katalog später ändert.
    optionen = messinhalt["anfrage"]["options"]
    return GespeicherteMessung(
        versuch=plan.name,
        modell=modell,
        beleg=beleg,
        variante=variante,
        antwort=messinhalt["antwort"],
        fehler=messinhalt["fehler"],
        leistung=lies_leistung(messinhalt["leistung"]),
        # get liefert bei fehlendem Kontextfenster None.
        kontextfenster=optionen.get("num_ctx"),
    )


def lies_leistung(angaben):
    """Überträgt die gespeicherten Leistungswerte in die Dataclass."""
    return messwerte.Leistung(
        seiten=angaben["seiten"],
        pdf_sekunden=angaben["pdf_sekunden"],
        bis_antwort_sekunden=angaben["bis_antwort_sekunden"],
        total_duration=angaben["total_duration"],
        load_duration=angaben["load_duration"],
        prompt_eval_duration=angaben["prompt_eval_duration"],
        eval_duration=angaben["eval_duration"],
        prompt_eval_count=angaben["prompt_eval_count"],
        eval_count=angaben["eval_count"],
    )


def lade_referenzwerte(plan, beleg):
    """Lädt die richtigen Werte eines Belegs als Dictionary."""
    return dateien.lade_json(dateien.bestimme_referenzdatei(plan, beleg))
