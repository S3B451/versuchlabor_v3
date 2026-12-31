"""Kennt alle Ordner und liest und schreibt JSON-Dateien."""

import json
from pathlib import Path

# __file__ ist der Pfad dieser Datei, parent der Ordner darüber.
LABOR = Path(__file__).parent
KATALOG = LABOR / "katalog"
LAEUFE = LABOR / "laeufe"
ERGEBNISSE = LABOR / "ergebnisse"
#vielleicht zentrales utils verzeichnis mit einstellungsdaeti?
# Diese beiden Ordner enthalten Originaldaten. Das Labor liest sie nur.
ARCHIV = LABOR.parent / "optimierung" / "messungen" / "haupt"
BELEGE = LABOR.parent.parent / "rechnungen_synthetisch"


def bestimme_messdatei(plan, modell, belegnummer, variante) -> Path:
    """Gibt an, wo die Messung gespeichert ist oder gespeichert wird."""
    if plan.messordner is None:
        messordner = LAEUFE / plan.name
    else:
        messordner = plan.messordner
    belegname = bestimme_belegname(belegnummer)
    return messordner / variante / modell / f"{belegname}.json"


def bestimme_belegname(belegnummer):#wahrscheinlich überflüssig nach umbau
    """Macht aus der Nummer eines Belegs seinen Namen. Aus 4 wird "SYN-04"."""
    # :02d füllt die Zahl links mit Nullen auf zwei Stellen auf.
    return f"SYN-{belegnummer:02d}"


def lade_json(pfad):
    text = pfad.read_text(encoding="utf-8")
    return json.loads(text)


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
