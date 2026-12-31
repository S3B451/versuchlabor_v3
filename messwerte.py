"""Beschreibt, was messen über einen Modellaufruf speichert und auswerten wieder liest."""

from dataclasses import dataclass

NANOSEKUNDEN_JE_SEKUNDE = 1_000_000_000
# Diesen Stoppgrund meldet Ollama, wenn die Antwort am Tokenlimit abbricht.
TOKENLIMIT = "length"


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
# slots=True erlaubt nur diese Namen. Ein Tippfehler wie leistung.begin bricht sofort ab.
# Zu Beginn ist noch nichts gemessen. Deshalb haben hier alle Felder einen Standardwert.
@dataclass(slots=True)
class Leistung:
    beginn: str | None = None
    ende: str | None = None
    seiten: int | None = None
    aufwaermfehler: str | None = None
    verbindungsversuche: int = 0
    pdf_sekunden: float | None = None
    aufruf_sekunden: float | None = None
    bis_antwort_sekunden: float | None = None
    # Ab hier stehen die Angaben von Ollama. Die vier Dauern sind Nanosekunden.
    total_duration: int | None = None
    load_duration: int | None = None
    prompt_eval_duration: int | None = None
    eval_duration: int | None = None
    prompt_eval_count: int | None = None
    eval_count: int | None = None
    prompt_eval_cached_count: int | None = None
