"""Gleicht Schreibweisen an, damit zum Beispiel 1.234,50 € und 1234.50 als gleich gelten."""

import re
import unicodedata
from datetime import date
from decimal import Decimal

# re.fullmatch prüft später, ob die ganze Zahl zum Muster passt.
# [0-9] steht für eine Ziffer, {1,2} für eine oder zwei Stellen und ? für einen optionalen Teil.
# Die Zahl vor dem Komma kann Tausendergruppen enthalten. Eine Gruppe hat drei Ziffern.
# Zum Beispiel 18.445 oder 1.234,50
DEUTSCHE_TAUSENDER = r"[0-9]{1,3}(\.[0-9]{3})+(,[0-9]{1,2})?"
# Zum Beispiel 1,234.50
ENGLISCHE_TAUSENDER = r"[0-9]{1,3}(,[0-9]{3})+\.[0-9]{2}"
# Zum Beispiel 1234 oder 1234,5 oder 1234.50
OHNE_TAUSENDER = r"[0-9]+([.,][0-9]{1,2})?"

# Die drei erlaubten Schreibweisen sind etwa 2026-07-08, 8. Juli 2026 und 08.07.26.
ISO_DATUM = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
DATUM_MIT_MONATSNAME = r"[0-9]{1,2}\.?\s+[a-zä]+\s+[0-9]{4}"
DATUM_MIT_ZIFFERN = r"[0-9]{1,2}[./-][0-9]{1,2}[./-]([0-9]{2}|[0-9]{4})"

# Die Monatsnamen sollen auch auf einem englisch eingerichteten Rechner funktionieren.
MONATE = {
    "januar": 1,
    "februar": 2,
    "märz": 3,
    "april": 4,
    "mai": 5,
    "juni": 6,
    "juli": 7,
    "august": 8,
    "september": 9,
    "oktober": 10,
    "november": 11,
    "dezember": 12,
}


def vereinheitliche(feld, wert):
    """Gleicht die Schreibweise je nach Feld an.

    Aus "8. Juli 2026" wird "08.07.2026". IBAN-Listen bleiben Listen.
    Rechnungsnummern vergleichen wir unverändert.
    """
    if feld == "Betrag_Brutto":
        return vereinheitliche_betrag(wert)

    # Ein einzelner IBAN-Text bleibt ein Text und stimmt mit keiner Referenzliste überein.
    # isinstance prüft, ob der Wert die angegebene Art hat.
    if feld == "IBAN" and isinstance(wert, list):
        return vereinheitliche_ibans(wert)

    # Ein Objekt oder eine Liste darf durch Umwandlung in Text keinen Treffer erhalten.
    if not isinstance(wert, str):
        return wert
    if "datum" in feld:
        return vereinheitliche_datum(wert)
    if feld == "Rechnungsteller":
        return vereinheitliche_namen(wert)
    return wert


def vereinheitliche_betrag(betrag):
    """Schreibt einen eindeutigen Betrag mit zwei Nachkommastellen, ohne zu runden.

    Der Text "18.445" enthält einen Tausenderpunkt und wird zu "18445.00".
    Die JSON-Zahl 18.445 hat drei Nachkommastellen und bleibt als "18.445" erhalten.
    Aus "€ -491,05" wird "-491.05". Bei "132,69 + 19 %" bleibt der ganze Text stehen.
    """
    # 1. Nur bei Text müssen wir entscheiden, welche Bedeutung der Punkt hat.
    if not isinstance(betrag, str):
        zahlentext = str(betrag)
        return formatiere_dezimalzahl(zahlentext)

    # 2. "Euro", "EUR" und "€" gleich behandeln. Zwei Währungsangaben sind mehrdeutig.
    betragstext = betrag.strip().replace("−", "-")
    grossgeschrieben = betragstext.upper()
    mit_eurozeichen = grossgeschrieben.replace("EURO", "€").replace("EUR", "€")
    if mit_eurozeichen.count("€") > 1:
        return betrag

    # 3. Das Vorzeichen kann vor oder hinter der Währung stehen, etwa "- € 12" oder "€ -12".
    # removeprefix entfernt ein führendes Eurozeichen, lstrip den Leerraum danach.
    ab_vorzeichen = mit_eurozeichen.removeprefix("€").lstrip()
    if ab_vorzeichen.startswith(("+", "-")):
        vorzeichen = ab_vorzeichen[0]
        # [1:] übernimmt den Rest nach dem Vorzeichen.
        ohne_vorzeichen = ab_vorzeichen[1:].lstrip()
    else:
        vorzeichen = ""
        ohne_vorzeichen = ab_vorzeichen

    # 4. Die Währung darf auch direkt vor oder nach der Zahl stehen.
    # Ein Eurozeichen mitten in der Zahl bleibt erhalten und scheitert am Zahlenmuster.
    ohne_waehrung = ohne_vorzeichen.removeprefix("€").removesuffix("€")
    ziffern = ohne_waehrung.strip()
    if ziffern.endswith((",-", ",–")):
        # Der Strich in "18.445,-" steht für null Cent. [:-1] lässt nur den Strich weg.
        mit_cent = ziffern[:-1] + "00"
    else:
        mit_cent = ziffern

    # 5. Nur die drei erlaubten Schreibweisen übernehmen. Zusätze bleiben damit erkennbar.
    if re.fullmatch(DEUTSCHE_TAUSENDER, mit_cent):
        ohne_gruppen = mit_cent.replace(".", "")
    elif re.fullmatch(ENGLISCHE_TAUSENDER, mit_cent):
        ohne_gruppen = mit_cent.replace(",", "")
    elif re.fullmatch(OHNE_TAUSENDER, mit_cent):
        ohne_gruppen = mit_cent
    else:
        return betrag

    mit_dezimalpunkt = ohne_gruppen.replace(",", ".")
    return formatiere_dezimalzahl(vorzeichen + mit_dezimalpunkt)


def formatiere_dezimalzahl(zahlentext):
    """Ergänzt fehlende Nullen. Aus "12.5" wird "12.50", "12.501" bleibt unverändert."""
    # Nur bei höchstens zwei Nachkommastellen darf .2f zum Einsatz kommen.
    if not re.fullmatch(r"[+-]?[0-9]+(\.[0-9]{1,2})?", zahlentext):
        return zahlentext
    # Decimal bewahrt alle Ziffern der Dezimalzahl.
    dezimalzahl = Decimal(zahlentext)
    return f"{dezimalzahl:.2f}"


def vereinheitliche_datum(datum):
    """Schreibt einen gültigen Kalendertag als Tag, Monat und Jahr mit Punkten.

    Aus "8. Juli 2026" oder "08.07.26" wird "08.07.2026".
    """
    # 1. Die Reihenfolge ergibt sich aus der Schreibweise. Fehlende Teile ergänzen wir nie.
    datumstext = datum.strip().lower()
    if re.fullmatch(ISO_DATUM, datumstext):
        jahr, monat, tag = datumstext.split("-")
    elif re.fullmatch(DATUM_MIT_MONATSNAME, datumstext):
        tagesangabe, monatsname, jahr = datumstext.split()
        if monatsname not in MONATE:
            return datum
        monat = MONATE[monatsname]
        tag = tagesangabe.removesuffix(".")
    elif re.fullmatch(DATUM_MIT_ZIFFERN, datumstext):
        # Zwei gleiche Trenner sind erforderlich. "08.07/26" bleibt deshalb unverändert.
        if datumstext.count(".") == 2:
            tag, monat, jahr = datumstext.split(".")
        elif datumstext.count("/") == 2:
            tag, monat, jahr = datumstext.split("/")
        elif datumstext.count("-") == 2:
            tag, monat, jahr = datumstext.split("-")
        else:
            return datum
    else:
        return datum

    # 2. In dieser Versuchsreihe bedeutet ein zweistelliges Jahr immer 20JJ.
    if len(jahr) == 2:
        volles_jahr = "20" + jahr
    else:
        volles_jahr = jahr

    # 3. Ungültige Modellangaben wie den 31. April unverändert zum Vergleich geben
    try:
        kalendertag = date(int(volles_jahr), int(monat), int(tag))
    except ValueError:
        return datum
    # strftime schreibt ein Datum nach einem Muster.
    return kalendertag.strftime("%d.%m.%Y")


def vereinheitliche_namen(name):
    """Gleicht Großschreibung, Unicode und Leerraum in Namen an.

    Aus "Elektro  Groß GmbH" und "ELEKTRO GROSS GMBH" wird jeweils "elektro gross gmbh".
    """
    # NFC vereinigt zum Beispiel ein A und separat gespeicherte Umlautpunkte zu Ä.
    name_einheitlich = unicodedata.normalize("NFC", name)
    # casefold behandelt auch ß und SS beim Vergleich gleich.
    klein = name_einheitlich.casefold()
    # split trennt bei jedem Leerraum. join setzt genau ein Leerzeichen zwischen die Wörter.
    woerter = klein.split()
    return " ".join(woerter)


def vereinheitliche_ibans(ibans):
    """Entfernt Leerraum, schreibt IBANs groß und sortiert die Liste.

    Aus ["de31 9006", "DE11 2000"] wird ["DE112000", "DE319006"].
    """
    bereinigt = []
    # Eine Rechnung kann mehrere Konten nennen. Jede IBAN wird für sich bereinigt.
    for iban in ibans:
        # str macht auch aus einer Zahl einen Text, falls das Modell keinen Text geliefert hat.
        iban_text = str(iban)
        # split zerlegt den Text an jedem Leerraum, auch an Zeilenumbrüchen.
        # Aus "de31 9006" wird ["de31", "9006"].
        gruppen = iban_text.split()
        # join setzt die Teile ohne Zwischenraum zusammen. Aus den Gruppen wird "de319006".
        ohne_leerraum = "".join(gruppen)
        bereinigt.append(ohne_leerraum.upper())
    # Auf der Rechnung ist die Reihenfolge der Konten beliebig. Sortiert lassen sich beide Listen
    # vergleichen. sorted behält auch Konten, die mehrfach vorkommen.
    return sorted(bereinigt)
