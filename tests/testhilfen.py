"""Stellt den Tests eine Beispielmessung bereit."""

import json
from dataclasses import asdict

import dateien
import messwerte
from auswerten import bewertung, laden

# fromkeys legt für jedes Feld einen Schlüssel mit dem Wert None an. Damit fehlt kein Feld.
VOLLSTAENDIGE_ANTWORT = json.dumps(dict.fromkeys(bewertung.FELDER))


def erstelle_testmessung(antwort) -> laden.GespeicherteMessung:
    """Simuliert einen ungestörten Aufruf für drei Seiten, der zwei Sekunden dauert."""
    leistung = messwerte.Leistung(
        seiten=3,
        verbindungsversuche=1,
        pdf_sekunden=0.3,
        bis_antwort_sekunden=2,
        total_duration=1_500_000_000,
        load_duration=500_000_000,
        prompt_eval_duration=700_000_000,
        eval_duration=300_000_000,
        prompt_eval_count=150,
        eval_count=50,
    )
    return laden.GespeicherteMessung(
        modell="testmodell",
        beleg="SYN-01",
        variante="G",
        antwort=antwort,
        stoppgrund="stop",
        fehler=None,
        leistung=leistung,
        kontextfenster=1000,
    )


def speichere_testmessung(plan, messung):
    """Speichert die Messung im selben Format wie ollama_aufruf.Messung."""
    # asdict macht aus der Dataclass ein Dictionary, denn JSON kennt keine Dataclasses.
    messinhalt = {
        "anfrage": {"options": {"num_ctx": messung.kontextfenster}},
        "antwort": messung.antwort,
        "stoppgrund": messung.stoppgrund,
        "fehler": messung.fehler,
        "leistung": asdict(messung.leistung),
    }
    messdatei = dateien.bestimme_messdatei(
        plan=plan, modell=messung.modell, beleg=messung.beleg, variante=messung.variante
    )
    dateien.speichere_json(messdatei, messinhalt)
