"""Schickt eine Anfrage an Ollama und wartet auf die Antwort."""

import copy
from dataclasses import dataclass

import httpx
import ollama

import messwerte

MODELL_GELADEN_HALTEN = "10m"


# @dataclass bündelt die Anfrage und das Ergebnis eines einzelnen Modellaufrufs.
@dataclass
class Messung:
    anfrage: dict
    # Entweder gibt es eine Antwort oder einen technischen Fehler. Das andere ist None.
    antwort: str | None
    # Ollama meldet bei regulärem Ende "stop" und am Tokenlimit "length".
    stoppgrund: str | None
    fehler: str | None
    leistung: messwerte.Leistung


def befrage_modell(verbindung, anfrage, bilder) -> Messung:
    """Fragt das Modell einmal ab und erfasst auch Zeitüberschreitungen und Ollama-Fehler."""
    # 1. Bilder in eine Kopie der Nachrichten einfügen
    # deepcopy kopiert auch die Dictionaries innerhalb der Liste.
    # Sonst würden die Bilder in der Anfrage für den nächsten Beleg und in der Messdatei stehen.
    nachrichten = copy.deepcopy(anfrage["messages"])
    # [-1] wählt die letzte Nachricht. Sie gehört bei allen Formaten zur Rolle „user“.
    nachrichten[-1]["images"] = bilder

    # 2. Die Anfrage einmal senden. Bei Verbindungsabbruch bleibt der Beleg offen.
    leistung = messwerte.Leistung()
    try:
        # chat wartet, bis die Antwort vollständig ist oder das Zeitlimit abläuft.
        ollama_antwort = verbindung.chat(
            model=anfrage["model"],
            messages=nachrichten,
            options=anfrage["options"],
            format=anfrage["format"],
            think=anfrage["think"],
            # Das Modell bleibt geladen, damit die nächste Anfrage schneller beginnt.
            keep_alive=MODELL_GELADEN_HALTEN,
        )
    except (httpx.TimeoutException, ollama.ResponseError) as ursache:
        # __name__ liefert die Art des Fehlers als Text, zum Beispiel ReadTimeout.
        return Messung(
            anfrage=anfrage,
            antwort=None,
            stoppgrund=None,
            fehler=f"{type(ursache).__name__}: {ursache}",
            leistung=leistung,
        )

    # 3. Die Angaben von Ollama unverändert übernehmen
    leistung.total_duration = ollama_antwort.total_duration
    leistung.load_duration = ollama_antwort.load_duration
    leistung.prompt_eval_duration = ollama_antwort.prompt_eval_duration
    leistung.eval_duration = ollama_antwort.eval_duration
    leistung.prompt_eval_count = ollama_antwort.prompt_eval_count
    leistung.eval_count = ollama_antwort.eval_count

    return Messung(
        anfrage=anfrage,
        antwort=ollama_antwort.message.content,
        stoppgrund=ollama_antwort.done_reason,
        fehler=None,
        leistung=leistung,
    )
