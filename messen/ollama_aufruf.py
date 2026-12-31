"""Schickt eine Anfrage an Ollama und wartet auf die Antwort."""

import copy
import time
from contextlib import closing
from dataclasses import dataclass

import httpx
import ollama

import messwerte

ADRESSE = "http://127.0.0.1:11434"
MODELL_GELADEN_HALTEN = "10m"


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
    leistung: messwerte.Leistung


def befrage_modell(plan, anfrage, bilder):
    """Liefert die Antwort oder den technischen Fehler mit den verfügbaren Messwerten."""
    # 1. Bilder in eine Kopie der Nachrichten einfügen
    # deepcopy kopiert auch die Dictionaries innerhalb der Liste.
    # Deshalb bleibt die Anfrage unverändert und wird ohne Bilder gespeichert.
    nachrichten = copy.deepcopy(anfrage["messages"])
    nachrichten[-1]["images"] = bilder

    # 2. Verbindung vorbereiten
    # Das Paket ollama 0.6.5 verwirft den Cache-Zähler. Deshalb sammeln wir die Rohantworten.
    # Wir übergeben append ohne Klammern. So kommt jede Antwort des Servers in die Liste.
    rohantworten = []
    verbindung = ollama.Client(
        host=ADRESSE,
        timeout=plan.zeitlimit_sekunden,
        event_hooks={"response": [rohantworten.append]},
    )

    # 3. Anfrage senden, bis eine Antwort oder ein Fehler vorliegt
    leistung = messwerte.Leistung()
    ollama_antwort = None
    fehler = None
    # closing schließt die Verbindung am Ende des Blocks, auch wenn das Programm abbricht.
    with closing(verbindung):
        while ollama_antwort is None and fehler is None:
            leistung.verbindungsversuche += 1
            # perf_counter ist eine Stoppuhr. Sie läuft unabhängig von der Uhrzeit des Rechners.
            start = time.perf_counter()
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
            except (httpx.TimeoutException, ollama.ResponseError) as ursache:
                # __name__ liefert die Art des Fehlers als Text, zum Beispiel ReadTimeout.
                fehler = f"{type(ursache).__name__}: {ursache}"
            # Ollama ist nicht da: warten und noch einmal versuchen.
            except (ConnectionError, httpx.TransportError):
                print(
                    "Ollama ist nicht erreichbar. "
                    f"Neuer Versuch in {plan.wartezeit_sekunden} Sekunden."
                )
                time.sleep(plan.wartezeit_sekunden)
            # Jeder Versuch überschreibt diesen Wert. Am Ende bleibt die Dauer des letzten stehen.
            leistung.aufruf_sekunden = time.perf_counter() - start

    # 4. Bei einem Fehler gibt es weder eine Antwort noch Angaben von Ollama
    if fehler is not None:
        return Messung(
            anfrage=anfrage,
            antwort=None,
            stoppgrund=None,
            fehler=fehler,
            sekunden=None,
            leistung=leistung,
        )

    # 5. Die Angaben von Ollama unverändert übernehmen
    leistung.total_duration = ollama_antwort.total_duration
    leistung.load_duration = ollama_antwort.load_duration
    leistung.prompt_eval_duration = ollama_antwort.prompt_eval_duration
    leistung.eval_duration = ollama_antwort.eval_duration
    leistung.prompt_eval_count = ollama_antwort.prompt_eval_count
    leistung.eval_count = ollama_antwort.eval_count
    # Die letzte Rohantwort gehört zu ollama_antwort. Ohne Cache-Zähler liefert get None.
    rohdaten = rohantworten[-1].json()
    leistung.prompt_eval_cached_count = rohdaten.get("prompt_eval_cached_count")

    # Die Rangliste nutzt weiterhin die gerundete Gesamtdauer in Sekunden.
    sekunden_gerundet = None
    if leistung.total_duration is not None:
        sekunden = leistung.total_duration / messwerte.NANOSEKUNDEN_JE_SEKUNDE
        sekunden_gerundet = round(sekunden, ndigits=1)
    return Messung(
        anfrage=anfrage,
        antwort=ollama_antwort.message.content,
        stoppgrund=ollama_antwort.done_reason,
        fehler=None,
        sekunden=sekunden_gerundet,
        leistung=leistung,
    )


def lies_ollama_version() -> str | None:
    """Fragt die Version des lokalen Servers ab."""
    try:
        antwort = httpx.get(f"{ADRESSE}/api/version")
        # raise_for_status löst einen Fehler aus, wenn der Server die Anfrage ablehnt.
        antwort.raise_for_status()
    except httpx.HTTPError as fehler:
        print(f"Ollama-Version unbekannt. Die Messung läuft weiter. {fehler}")
        return None
    return antwort.json()["version"]


def lies_modellangaben(ollama_name) -> dict | None:
    """Liest Digest und Speichergrößen des geladenen Modells aus der Prozessliste."""
    with closing(ollama.Client(host=ADRESSE, timeout=5)) as verbindung:
        try:
            prozesse = verbindung.ps()
        except (ConnectionError, httpx.HTTPError, ollama.ResponseError, ValueError) as fehler:
            print(
                f"{ollama_name} – Prozessliste nicht verfügbar. Die Messung läuft weiter. {fehler}"
            )
            return None

    for geladen in prozesse.models:
        if ollama_name in (geladen.model, geladen.name):
            # model_dump übernimmt nur die genannten Felder aus der Ollama-Antwort.
            return geladen.model_dump(include={"digest", "size", "size_vram"})

    print(f"{ollama_name} fehlt in der Prozessliste. Die Modellangaben bleiben unbekannt.")
    return None
