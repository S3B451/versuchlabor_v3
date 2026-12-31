"""Legt fest, welche Belege zu einem Lauf gehören und in welcher Reihenfolge."""

import sys

import pymupdf

import dateien


def lege_belege_fest(plan) -> list[str]:
    """Liefert die Beleg-IDs für die Messung und speichert die Auswahl beim ersten Start."""
    # 1. Beim Neustart gilt die gespeicherte Auswahl, auch wenn PDFs hinzugekommen sind.
    auswahldatei = dateien.bestimme_auswahldatei(plan)
    if auswahldatei.is_file():
        belege = lade_auswahl(plan)
    elif plan.belege is None:
        belege = suche_belege(plan)
    else:
        belege = bestimme_belegnamen(plan)

    # 2. Fehlerhafte Eingaben vor dem ersten Modellaufruf melden
    pruefe_eingaben(plan, belege)

    # 3. Erst eine geprüfte Auswahl speichern
    if not auswahldatei.is_file():
        dateien.speichere_json(auswahldatei, {"batch": plan.batch, "belege": belege})
    return belege


def lade_belege(plan) -> list[str]:
    """Liefert die Beleg-IDs für die Auswertung. Die PDFs bleiben ungeöffnet."""
    if dateien.bestimme_auswahldatei(plan).is_file():
        return lade_auswahl(plan)
    # Das Archiv und frühere Läufe haben keine Auswahldatei. Ihre Belege stehen im Plan.
    if plan.belege is not None:
        return bestimme_belegnamen(plan)
    sys.exit(
        f"Für den Lauf {plan.name} gibt es noch keine Belegauswahl. Starte zuerst die Messung."
    )


def lade_auswahl(plan) -> list[str]:
    """Lädt die gespeicherte Auswahl und stoppt, wenn der Plan inzwischen andere Belege nennt."""
    auswahldatei = dateien.bestimme_auswahldatei(plan)
    auswahl = dateien.lade_json(auswahldatei)
    anderer_batch = auswahl["batch"] != plan.batch
    # Bei None nennt der Plan keine Belege. Dann gibt es nichts zu vergleichen.
    andere_belege = plan.belege is not None and auswahl["belege"] != bestimme_belegnamen(plan)
    if anderer_batch or andere_belege:
        sys.exit(
            f"Der Lauf {plan.name} wurde mit anderen Belegen begonnen. "
            "Gib dem geänderten Plan einen neuen Namen. "
            f"Die bisherige Auswahl steht in {auswahldatei}."
        )
    return auswahl["belege"]


def bestimme_belegnamen(plan) -> list[str]:
    """Übersetzt synthetische Nummern in Beleg-IDs. Aus 4 wird SYN-04."""
    if plan.batch != "synthetisch":
        return plan.belege

    belege = []
    for nummer in plan.belege:
        # :02d ergänzt bei einstelligen Nummern eine Null.
        belege.append(f"SYN-{nummer:02d}")
    return belege


def suche_belege(plan) -> list[str]:
    """Liest die Beleg-IDs in alphabetischer Reihenfolge aus dem PDF-Ordner."""
    ordner = dateien.bestimme_belegordner(plan)
    belege = []
    # iterdir liefert die Einträge des Ordners. stem lässt die Dateiendung weg.
    for pfad in sorted(ordner.iterdir()):
        if pfad.suffix.lower() == ".pdf" and pfad.is_file():
            belege.append(pfad.stem)
    return belege


def pruefe_eingaben(plan, belege):
    """Meldet doppelte Einträge sowie fehlende und unlesbare Dateien vor dem Messen."""
    ordner = dateien.bestimme_belegordner(plan)
    if not belege:
        sys.exit(
            f"Keine Belege für {plan.name} ausgewählt. Prüfe den Plan und den Ordner {ordner}."
        )

    # 1. Alle Fehler sammeln, damit du sie auf einmal beheben kannst
    # Zwei gleiche Einträge würden dieselbe Messdatei zweimal schreiben.
    fehler = []
    for modell in suche_doppelte(plan.modelle):
        fehler.append(f"Modell doppelt: {modell}")
    for variante in suche_doppelte(plan.varianten):
        fehler.append(f"Variante doppelt: {variante}")
    for beleg in suche_doppelte(belege):
        fehler.append(f"Beleg doppelt: {beleg}")

    for beleg in belege:
        # is_file prüft nur, ob die Datei existiert. Die Referenzwerte bleiben ungelesen.
        referenz = dateien.bestimme_referenzdatei(plan, beleg)
        if not referenz.is_file():
            fehler.append(f"Datei fehlt: {referenz}")

        pdf = dateien.bestimme_pdf_datei(plan, beleg)
        pdf_fehler = suche_pdf_fehler(pdf)
        if pdf_fehler is not None:
            fehler.append(pdf_fehler)

    # 2. Fehler melden und den Start abbrechen
    if fehler:
        for meldung in fehler:
            print(meldung)
        sys.exit(f"Der Lauf {plan.name} startet erst, wenn die Eingaben korrigiert sind.")


def suche_doppelte(eintraege) -> list[str]:
    """Nennt jeden Eintrag, der schon einmal vorkam. Aus ["G", "I", "G"] wird ["G"]."""
    doppelte = []
    # Eine Menge (set) merkt sich jeden Wert nur einmal und findet ihn schnell wieder.
    bisherige = set()
    for eintrag in eintraege:
        # Unter Windows bezeichnen "Rechnung" und "rechnung" dieselbe Datei.
        kleingeschrieben = eintrag.lower()
        if kleingeschrieben in bisherige:
            doppelte.append(eintrag)
        bisherige.add(kleingeschrieben)
    return doppelte


def suche_pdf_fehler(pdf) -> str | None:
    """Öffnet die PDF zur Probe. Sonst bräche der Lauf erst bei diesem Beleg ab."""
    if not pdf.is_file():
        return f"Datei fehlt: {pdf}"
    try:
        with pymupdf.open(pdf) as geoeffnete_pdf:
            # needs_pass zeigt an, dass die Datei ein Passwort verlangt.
            if geoeffnete_pdf.needs_pass:
                return f"PDF mit Passwort: {pdf}"
    except pymupdf.FileDataError:
        return f"PDF beschädigt: {pdf}"
    return None
