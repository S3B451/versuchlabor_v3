"""Setzt Prompt, Schema und Modelleinstellungen zu einer Anfrage zusammen."""

import json
from dataclasses import dataclass
from pathlib import Path

import dateien


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Modelleinstellungen:
    # Unter diesem Namen kennt Ollama das Modell.
    ollama_name: str
    # Bestimmt, wie wir die Aufgabe an das Modell schicken.
    nachrichtenformat: str
    # "schema" gibt das ganze Schema vor, "json" nur das Format JSON.
    ausgabeformat: str
    # None bedeutet: Die Anfrage macht dazu keine Angabe.
    denken: bool | None
    optionen: dict


@dataclass
class Bausteine:
    # Aus dieser Variante stammen Systemtext und Prompt.
    prompt_variante: str
    systemtext: str
    prompt: str
    schema: dict
    # Nur NuExtract liest diese Datei. Die Vorlage gehört zur Variante des Schemas.
    vorlagendatei: Path


def erstelle_anfragen(plan):
    """Baut alle Anfragen beim Start. Änderungen am Katalog wirken erst beim nächsten Start."""
    anfragen = {}
    for modell in plan.modelle:
        for variante in plan.varianten:
            # Modell und Variante bilden zusammen den Schlüssel, zum Beispiel ("qwen3.5", "G").
            anfragen[(modell, variante)] = erstelle_anfrage(modell, variante)
    return anfragen


def erstelle_anfrage(modell, variante):
    """Liefert die Anfrage ohne die Bilder des Belegs."""
    # 1. Einstellungen und Texte aus dem Katalog laden
    einstellungen = lade_modelleinstellungen(modell)
    bausteine = lade_variante(variante)

    # 2. Nachrichten im Format des Modells zusammenstellen
    if einstellungen.nachrichtenformat == "nuextract":
        nachrichten = erstelle_nuextract_nachrichten(bausteine)
    elif einstellungen.nachrichtenformat == "granite" and bausteine.prompt_variante == "A":
        nachrichten = erstelle_granite_nachrichten(bausteine)
    else:
        nachrichten = erstelle_nachrichten(bausteine)

    # 3. Festlegen, welche Ausgabe Ollama erzwingt
    # Auch NuExtract bekommt hier das Schema, zusätzlich zur Vorlage in den Nachrichten.
    if einstellungen.ausgabeformat == "schema":
        format_fuer_ollama = bausteine.schema
    else:
        format_fuer_ollama = "json"

    return {
        "model": einstellungen.ollama_name,
        "messages": nachrichten,
        "options": einstellungen.optionen,
        "format": format_fuer_ollama,
        "think": einstellungen.denken,
    }


def lade_modelleinstellungen(modell):
    alle_modelle = dateien.lade_json(dateien.KATALOG / "modelle.json")
    eintrag = alle_modelle[modell]
    return Modelleinstellungen(
        ollama_name=eintrag["model"],
        nachrichtenformat=eintrag["nachrichtenformat"],
        ausgabeformat=eintrag["format"],
        denken=eintrag["think"],
        optionen=eintrag["options"],
    )


def lade_variante(variante):
    """Lädt Prompt und Schema einer Variante aus dem Katalog."""
    # 1. Herkunft von Prompt und Schema bestimmen
    # split trennt den Text an "_mit_". Aus "F_mit_B" wird ["F", "B"], aus "G" wird ["G"].
    # [0] ist der erste Teil, [-1] der letzte. Bei "G" ist beides G.
    varianten_teile = variante.split("_mit_")
    prompt_variante = varianten_teile[0]
    schema_variante = varianten_teile[-1]
    varianten_ordner = dateien.KATALOG / "varianten"
    prompt_ordner = varianten_ordner / prompt_variante
    schema_ordner = varianten_ordner / schema_variante

    # 2. Systemtext und Prompt aus derselben Variante lesen
    systemdatei = prompt_ordner / "system.txt"
    promptdatei = prompt_ordner / "prompt.txt"
    # strip entfernt Leerzeichen und Zeilenumbrüche am Anfang und am Ende.
    systemtext = systemdatei.read_text(encoding="utf-8").strip()
    prompt = promptdatei.read_text(encoding="utf-8").strip()

    # 3. Schema laden und den Pfad zur zugehörigen Vorlage merken
    schema = dateien.lade_json(schema_ordner / "schema.json")
    return Bausteine(
        prompt_variante=prompt_variante,
        systemtext=systemtext,
        prompt=prompt,
        schema=schema,
        vorlagendatei=schema_ordner / "template.json",
    )


def erstelle_nachrichten(bausteine):
    """Schreibt Prompt und Schema in einen gemeinsamen Auftrag. So arbeiten die meisten Modelle."""
    schematext = verdichte_json(bausteine.schema)
    auftrag = (
        f"{bausteine.prompt}\n"
        f"JSON Schema\n{schematext}\n"
        "Gib ausschließlich das ausgefüllte Objekt zurück."
    )
    return [
        {"role": "system", "content": bausteine.systemtext},
        {"role": "user", "content": auftrag},
    ]


def erstelle_granite_nachrichten(bausteine):
    """Ergänzt für Granite einen englischen Zusatz.

    So lief Variante A in der ersten Versuchsreihe. Deshalb bleibt sie damit vergleichbar.
    """
    schematext = verdichte_json(bausteine.schema)
    auftrag = (
        f"{bausteine.prompt}\n"
        "Extract structured data from this document.\n"
        f"JSON Schema:\n{schematext}\n"
        "Return an instance with extracted values only."
    )
    return [
        {"role": "system", "content": bausteine.systemtext},
        {"role": "user", "content": auftrag},
    ]


def erstelle_nuextract_nachrichten(bausteine):
    """Schreibt die Vorlage und den Auftrag in getrennte Nachrichten für NuExtract."""
    vorlage = dateien.lade_json(bausteine.vorlagendatei)
    vorlagentext = verdichte_json(vorlage)
    anweisungen = f"{bausteine.systemtext}\n{bausteine.prompt}"
    return [
        {"role": "template", "content": vorlagentext},
        {"role": "instructions", "content": anweisungen},
        # Diese Nachricht nimmt später die Bilder auf.
        {"role": "user", "content": ""},
    ]


def verdichte_json(inhalt):  # vielleicht als schalter.. oder reagioeren die modelle nicht darauf?
    """Schreibt JSON in eine Zeile und spart Leerzeichen zwischen den Einträgen.

    Aus {"type": "object"} wird '{"type":"object"}'.
    """
    # separators legt die Trennzeichen fest. Sonst stünde hinter jedem ein Leerzeichen.
    return json.dumps(inhalt, ensure_ascii=False, separators=(",", ":"))
