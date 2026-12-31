"""Schickt eine Anfrage an Ollama und wartet auf die Antwort."""

import copy
import time
from dataclasses import dataclass

import httpx
import ollama

ADRESSE = "http://127.0.0.1:11434"
MODELL_GELADEN_HALTEN = "10m"
NANOSEKUNDEN_JE_SEKUNDE = 1_000_000_000


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Messung:
    anfrage: dict
    # Entweder gibt es eine Antwort oder einen technischen Fehler. Das andere ist None.
    antwort: str | None
    # Ollama meldet bei regulärem Ende "stop" und am Tokenlimit "length".
    stoppgrund: str | None
    fehler: str | None
    sekunden: float | None


def befrage_modell(plan, anfrage, bilder):
    """Liefert die Messung mit der Antwort des Modells oder mit dem technischen Fehler."""
    # 1. Verbindung vorbereiten und Bilder in die letzte Nachricht einfügen
    verbindung = ollama.Client(host=ADRESSE, timeout=plan.zeitlimit_sekunden)

    # deepcopy kopiert auch die Dictionaries innerhalb der Liste.
    # Deshalb bleibt die Anfrage unverändert und wird ohne Bilder gespeichert.
    nachrichten = copy.deepcopy(anfrage["messages"])
    nachrichten[-1]["images"] = bilder

    # 2. Anfrage senden und bei einer unterbrochenen Verbindung erneut versuchen
    while True:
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
        # Ollama braucht zu lange oder meldet einen Fehler: festhalten und weitermachen.
        except (httpx.TimeoutException, ollama.ResponseError) as fehler:
            return Messung(
                anfrage=anfrage, antwort=None, stoppgrund=None, fehler=str(fehler), sekunden=None
            )
        # Ollama ist nicht da: warten und noch einmal versuchen.
        except (ConnectionError, httpx.TransportError):
            print(
                "Ollama ist nicht erreichbar. "
                f"Neuer Versuch in {plan.wartezeit_sekunden} Sekunden."
            )
            time.sleep(plan.wartezeit_sekunden)
            continue

        # 3. Die von Ollama gemeldeten Nanosekunden in Sekunden umrechnen
        sekunden_gerundet = None
        if ollama_antwort.total_duration is not None:
            sekunden = ollama_antwort.total_duration / NANOSEKUNDEN_JE_SEKUNDE
            sekunden_gerundet = round(sekunden, ndigits=1)
        return Messung(
            anfrage=anfrage,
            antwort=ollama_antwort.message.content,
            stoppgrund=ollama_antwort.done_reason,
            fehler=None,
            sekunden=sekunden_gerundet,
        )
