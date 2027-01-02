"""Beschreibt, was messen über einen Modellaufruf speichert und auswerten wieder liest."""

from dataclasses import dataclass


# @dataclass fasst die Messwerte eines Aufrufs zusammen.
# slots=True erlaubt nur diese Namen. Ein Tippfehler wie leistung.seite bricht sofort ab.
# Zu Beginn ist noch nichts gemessen. Deshalb haben hier alle Felder einen Standardwert.
@dataclass(slots=True)
class Leistung:
    seiten: int | None = None
    pdf_sekunden: float | None = None
    bis_antwort_sekunden: float | None = None
    # Ab hier stehen die Angaben von Ollama. Die vier Dauern sind Nanosekunden.
    total_duration: int | None = None
    load_duration: int | None = None
    prompt_eval_duration: int | None = None
    eval_duration: int | None = None
    prompt_eval_count: int | None = None
    eval_count: int | None = None
