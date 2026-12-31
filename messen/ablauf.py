"""Befragt die Modelle und speichert jede Messung als JSON-Datei."""

from dataclasses import asdict

import dateien
from messen import anfragebau, ollama_aufruf, pdf_bilder


def messe_modelle(plan):
    """Misst jede Kombination aus Modell, Beleg und Variante, die im Plan steht."""
    # Ein eigener Messordner verweist auf Originaldaten. Auch Lücken bleiben dort unangetastet.
    if plan.messordner is not None:
        print(f"Das Archiv {plan.name} wird nur ausgewertet.")
        return

    print(f"Der Lauf {plan.name} startet.")

    for modell in plan.modelle:
        for belegnummer in plan.belege:
            for variante in plan.varianten:
                # Beim Neustart überspringen wir jede vorhandene Messdatei.
                # Das gilt auch für gespeicherte Fehler.
                messdatei = dateien.bestimme_messdatei(
                    plan=plan, modell=modell, belegnummer=belegnummer, variante=variante
                )
                if messdatei.exists():
                    continue

                # 1. Beleg in Bilder umwandeln
                bilder = pdf_bilder.wandle_beleg_um(belegnummer, plan.aufloesung_dpi)

                # 2. Prompt, Schema und Modelleinstellungen zusammensetzen
                anfrage = anfragebau.erstelle_anfrage(modell, variante)

                # 3. Modell befragen
                messung = ollama_aufruf.befrage_modell(plan, anfrage, bilder)

                # 4. Messung sofort speichern, damit sie bei einem Abbruch erhalten bleibt
                # JSON kennt keine Dataclasses. Deshalb macht asdict daraus ein Dictionary.
                messinhalt = asdict(messung)
                dateien.speichere_json(messdatei, messinhalt)

                # 5. Stand melden
                if messung.stoppgrund == "length":
                    stand = "Tokenlimit erreicht. Die Teilantwort bleibt zur Fehlersuche erhalten." #würde ich auch als fehler betiteln und auch als fehler speichern??
                elif messung.fehler is None:
                    stand = "Antwort gespeichert."
                else:
                    stand = f"Fehler gespeichert. {messung.fehler}"
                # stem ist der Dateiname ohne Endung, hier also der Name des Belegs.
                print(f"{modell}, {messdatei.stem}, Variante {variante}: {stand}")

    # Erst die Auswertung prüft, welche der vorhandenen Dateien lesbar sind.
    print(f"Der Messschritt für den Lauf {plan.name} ist abgeschlossen.")
