"""Hält fest, unter welchen Bedingungen ein Lauf gemessen wird, und stoppt bei Änderungen."""

import subprocess
import sys
from dataclasses import asdict, dataclass

import dateien
from messen import anfragebau, ollama_aufruf


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Laufumgebung:
    aufloesung_dpi: int
    zeitlimit_sekunden: int
    ollama_version: str | None
    gpu: str | None
    treiber: str | None
    modelle: dict


def pruefe_versuchsbedingungen(plan, belege, anfragen):
    """Stoppt einen Neustart, wenn frühere Messungen unter anderen Bedingungen entstanden sind."""
    abweichungen = []

    # 1. Auflösung und Zeitlimit stehen in umgebung.json. Beim ersten Start fehlt die Datei noch.
    umgebungsdatei = dateien.bestimme_umgebungsdatei(plan)
    if umgebungsdatei.is_file():
        umgebung = dateien.lade_json(umgebungsdatei)
        bisherige_dpi = umgebung["aufloesung_dpi"]
        if bisherige_dpi != plan.aufloesung_dpi:
            abweichungen.append(
                f"Auflösung: bisher {bisherige_dpi} DPI, jetzt {plan.aufloesung_dpi} DPI"
            )
        bisheriges_zeitlimit = umgebung["zeitlimit_sekunden"]
        if bisheriges_zeitlimit != plan.zeitlimit_sekunden:
            abweichungen.append(
                f"Zeitlimit: bisher {bisheriges_zeitlimit} s, jetzt {plan.zeitlimit_sekunden} s"
            )

    # 2. Prompt, Schema und Modelleinstellungen stehen als Anfrage in jeder Messdatei
    for modell in plan.modelle:
        for variante in plan.varianten:
            if wurde_anders_gemessen(
                plan=plan,
                modell=modell,
                belege=belege,
                variante=variante,
                anfrage=anfragen[(modell, variante)],
            ):
                abweichungen.append(
                    f"{modell}, Variante {variante}: Prompt, Schema oder Einstellungen geändert"
                )

    # 3. Abweichungen melden und den Start abbrechen
    if abweichungen:
        for abweichung in abweichungen:
            print(abweichung)
        sys.exit(
            f"Der Lauf {plan.name} wurde unter anderen Bedingungen begonnen. "
            "Gib dem geänderten Plan einen neuen Namen."
        )


def wurde_anders_gemessen(plan, modell, belege, variante, anfrage):
    """Vergleicht die heutige Anfrage mit den Anfragen aller vorhandenen Messungen."""
    for beleg in belege:
        messdatei = dateien.bestimme_messdatei(
            plan=plan, modell=modell, beleg=beleg, variante=variante
        )
        if not messdatei.is_file():
            continue
        messinhalt = dateien.lade_messinhalt(messdatei)
        # Eine beschädigte Messdatei meldet später die Auswertung.
        if messinhalt is None:
            continue
        if messinhalt["anfrage"] != anfrage:
            return True
    return False


def speichere_umgebung(plan, modell):
    """Speichert die Angaben zum geladenen Modell und stoppt, wenn es aktualisiert wurde."""
    # 1. Vorhandene Angaben laden oder beim ersten Modell neu anlegen
    pfad = dateien.bestimme_umgebungsdatei(plan)
    if pfad.exists():
        umgebung = dateien.lade_json(pfad)
    else:
        gpu, treiber = lies_grafikkarte()
        lauf = Laufumgebung(
            aufloesung_dpi=plan.aufloesung_dpi,
            zeitlimit_sekunden=plan.zeitlimit_sekunden,
            ollama_version=ollama_aufruf.lies_ollama_version(),
            gpu=gpu,
            treiber=treiber,
            modelle={},
        )
        umgebung = asdict(lauf)

    # 2. Das Modell beim ersten Mal eintragen
    einstellungen = anfragebau.lade_modelleinstellungen(modell)
    modellangaben = ollama_aufruf.lies_modellangaben(einstellungen.ollama_name)
    bisherige_angaben = umgebung["modelle"].get(modell)
    if bisherige_angaben is None:
        umgebung["modelle"][modell] = modellangaben
        dateien.speichere_json(pfad, umgebung)
        return

    # 3. Bei einem Neustart die Version vergleichen
    # Der Digest ist die Prüfsumme des Modells. Nach einem Update ist er ein anderer.
    if modellangaben is not None and modellangaben["digest"] != bisherige_angaben["digest"]:
        sys.exit(
            f"{modell} wurde seit Beginn des Laufs {plan.name} aktualisiert. "
            "Gib dem Plan einen neuen Namen, damit sich beide Versionen nicht mischen."
        )


def lies_grafikkarte() -> tuple[str | None, str | None]:
    """Liest einmalig den Namen und die Treiberversion der ersten NVIDIA-Karte."""
    # check_output liefert die Ausgabe des Programms als Text und meldet einen Fehler beim Abbruch.
    befehl = ["nvidia-smi", "--id=0", "--query-gpu=name,driver_version", "--format=csv,noheader"]
    try:
        ausgabe = subprocess.check_output(befehl, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError) as fehler:
        print(f"GPU und Treiber unbekannt. Die Messung läuft weiter. {fehler}")
        return None, None
    if "," not in ausgabe:
        print("nvidia-smi lieferte keine Angaben zu GPU und Treiber. Die Messung läuft weiter.")
        return None, None
    # Aus "NVIDIA GeForce RTX 4070, 591.44" werden zwei Texte. strip entfernt den Leerraum.
    name, treiber = ausgabe.split(",")
    return name.strip(), treiber.strip()
