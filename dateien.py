"""Kennt alle Ordner und Dateipfade und liest und schreibt JSON-Dateien."""

import json
from pathlib import Path

# __file__ ist der Pfad dieser Datei, parent der Ordner darüber.
LABOR = Path(__file__).parent
KATALOG = LABOR / "katalog"
EINGABEN = LABOR / "eingaben"
LAEUFE = LABOR / "laeufe"
ERGEBNISSE = LABOR / "ergebnisse"
# vielleicht zentrales utils verzeichnis mit einstellungsdaeti?
# Diese beiden Ordner enthalten Originaldaten. Das Labor liest sie nur.
ARCHIV = LABOR.parent / "optimierung" / "messungen" / "haupt"
SYNTHETISCHE_BELEGE = LABOR.parent.parent / "rechnungen_synthetisch"


def bestimme_laufordner(plan) -> Path:
    """Nennt den Ordner mit den Messungen. Nur das Archiv hat dafür einen eigenen Ort im Plan."""
    if plan.messordner is None:
        return LAEUFE / plan.name
    return plan.messordner


def bestimme_auswahldatei(plan) -> Path:
    return bestimme_laufordner(plan) / "belege.json"


def bestimme_umgebungsdatei(plan) -> Path:
    return bestimme_laufordner(plan) / "umgebung.json"


def bestimme_belegordner(plan) -> Path:
    if plan.batch == "synthetisch":
        return SYNTHETISCHE_BELEGE
    return EINGABEN / plan.batch / "belege"


def bestimme_pdf_datei(plan, beleg) -> Path:
    return bestimme_belegordner(plan) / f"{beleg}.pdf"


def bestimme_referenzdatei(plan, beleg) -> Path:
    if plan.batch == "synthetisch":
        return SYNTHETISCHE_BELEGE / f"{beleg}.json"
    return EINGABEN / plan.batch / "referenzen" / f"{beleg}.json"


def bestimme_messdatei(plan, modell, beleg, variante) -> Path:
    """Gibt an, wo die Messung gespeichert ist oder gespeichert wird."""
    return bestimme_laufordner(plan) / variante / modell / f"{beleg}.json"


def lade_json(pfad):
    text = pfad.read_text(encoding="utf-8")
    return json.loads(text)


def lade_messinhalt(messdatei) -> dict | None:
    """Liest eine Messdatei. Ist sie beschädigt, kommt None zurück."""
    try:
        messinhalt = lade_json(messdatei)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    # Auch null und [] sind gültiges JSON. Nur ein Objekt hat benannte Einträge.
    if not isinstance(messinhalt, dict):
        return None
    return messinhalt


def speichere_json(pfad, inhalt):
    # mkdir legt den Ordner an, falls es ihn noch nicht gibt.
    pfad.parent.mkdir(parents=True, exist_ok=True)
    # ensure_ascii=False lässt Umlaute lesbar. indent=2 rückt die Einträge ein.
    text = json.dumps(inhalt, ensure_ascii=False, indent=2)
    # Erst die fertige Datei bekommt den Namen, nach dem der nächste Lauf sucht.
    # Bei einem Abbruch bleibt höchstens SYN-04.json.tmp zurück. Der Neustart misst erneut.
    temporaere_datei = pfad.with_suffix(".json.tmp")
    temporaere_datei.write_text(text, encoding="utf-8")
    # replace benennt die geschlossene Datei im selben Ordner in einem Schritt um.
    temporaere_datei.replace(pfad)
