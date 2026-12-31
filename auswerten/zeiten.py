"""Stellt die Messzeiten je Aufruf dar und fasst sie je Modell und Variante zusammen."""

from dataclasses import dataclass

import pandas

import messwerte
from auswerten import bewertung


# @dataclass erzeugt eine Klasse, die nur Werte mit festen Namen zusammenhält.
@dataclass
class Messzeit:
    modell: str
    variante: str
    beleg: str
    seiten: int
    seitenklasse: str
    regulaer: bool
    fehlschlag: bool
    ursache: str | None
    fehlende_schluessel: str
    wartezeit: bool
    verbindungsversuche: int
    aufwaermfehler: str | None
    bis_antwort_sekunden: float
    pdf_sekunden: float | None
    aufruf_sekunden: float | None
    ollama_sekunden: float | None
    inferenz_sekunden: float | None
    laden_sekunden: float | None
    eingabe_sekunden: float | None
    ausgabe_sekunden: float | None
    eingabetoken: int | None
    ausgabetoken: int | None
    cache_token: int | None
    cache: str
    kontextfenster: int | None
    kontext_prozent: float | None
    beginn: str
    ende: str
    gpu_grundlast_mib: int | None
    gpu_spitze_mib: int | None


@dataclass
class Zeitbericht:
    messzeiten: pandas.DataFrame
    uebersicht: pandas.DataFrame


def erstelle_messzeit(messung, gelesene_antwort, speicherbelegung):
    """Überträgt die Leistungswerte eines Aufrufs in eine Zeile des Blatts Messzeiten."""
    # 1. Fehlende Pflichtschlüssel suchen. Nach einem Fehlschlag gibt es keine Ausgabe zu prüfen.
    fehlschlag = gelesene_antwort.fehler is not None
    fehlende_schluessel = []
    if not fehlschlag:
        for feld in bewertung.FELDER:
            if feld not in gelesene_antwort.ausgabe:
                fehlende_schluessel.append(feld)

    # 2. Nur ungestörte Aufrufe mit vollständiger Antwort zählen für die Zeitkennzahlen
    leistung = messung.leistung
    wartezeit = leistung.verbindungsversuche > 1
    regulaer = (
        not fehlschlag
        and not fehlende_schluessel
        and not wartezeit
        and leistung.aufwaermfehler is None
    )

    return Messzeit(
        modell=messung.modell,
        variante=messung.variante,
        beleg=messung.beleg,
        seiten=leistung.seiten,
        seitenklasse=bestimme_seitenklasse(leistung.seiten),
        regulaer=regulaer,
        fehlschlag=fehlschlag,
        ursache=gelesene_antwort.fehler,
        # join verbindet die Namen zu einem Text, zum Beispiel "IBAN, Betrag_Brutto".
        fehlende_schluessel=", ".join(fehlende_schluessel),
        wartezeit=wartezeit,
        verbindungsversuche=leistung.verbindungsversuche,
        aufwaermfehler=leistung.aufwaermfehler,
        bis_antwort_sekunden=leistung.bis_antwort_sekunden,
        pdf_sekunden=leistung.pdf_sekunden,
        aufruf_sekunden=leistung.aufruf_sekunden,
        ollama_sekunden=berechne_sekunden(leistung.total_duration),
        inferenz_sekunden=berechne_inferenz_sekunden(leistung),
        laden_sekunden=berechne_sekunden(leistung.load_duration),
        eingabe_sekunden=berechne_sekunden(leistung.prompt_eval_duration),
        ausgabe_sekunden=berechne_sekunden(leistung.eval_duration),
        eingabetoken=leistung.prompt_eval_count,
        ausgabetoken=leistung.eval_count,
        cache_token=leistung.prompt_eval_cached_count,
        cache=bestimme_cache_status(leistung.prompt_eval_cached_count),
        kontextfenster=messung.kontextfenster,
        kontext_prozent=berechne_kontext_prozent(leistung, messung.kontextfenster),
        beginn=leistung.beginn,
        ende=leistung.ende,
        gpu_grundlast_mib=speicherbelegung.grundlast_mib,
        gpu_spitze_mib=speicherbelegung.spitze_mib,
    )


def berechne_sekunden(nanosekunden) -> float | None:
    """Rechnet Nanosekunden in Sekunden um. Aus 500 Millionen wird 0,5."""
    if nanosekunden is None:
        return None
    return nanosekunden / messwerte.NANOSEKUNDEN_JE_SEKUNDE


def berechne_inferenz_sekunden(leistung) -> float | None:
    """Zieht die Ladezeit von der Gesamtdauer ab. Übrig bleibt die Rechenzeit des Modells."""
    if leistung.total_duration is None or leistung.load_duration is None:
        return None
    return berechne_sekunden(leistung.total_duration - leistung.load_duration)


def berechne_kontext_prozent(leistung, kontextfenster) -> float | None:
    """Berechnet, wie voll das Kontextfenster war. 200 von 1.000 Tokens ergeben 20 Prozent."""
    if leistung.prompt_eval_count is None or leistung.eval_count is None:
        return None
    if kontextfenster is None or kontextfenster == 0:
        return None
    # Wiederverwendete Tokens sind in prompt_eval_count bereits enthalten.
    belegte_tokens = leistung.prompt_eval_count + leistung.eval_count
    return 100 * belegte_tokens / kontextfenster


def bestimme_cache_status(cache_token):
    """Unterscheidet, ob Ollama Tokens wiederverwendet hat oder ob die Angabe fehlt."""
    if cache_token is None:
        return "unbekannt"
    if cache_token == 0:
        return "ohne"
    return "mit"


def bestimme_seitenklasse(seiten):
    """Ordnet die Seitenzahl einer Gruppe zu. Zwei und drei Seiten gehören zu „2–3“."""
    if seiten == 1:
        return "1"
    if seiten <= 3:
        return "2–3"
    if seiten <= 10:
        return "4–10"
    return "über 10"


def erstelle_zeitbericht(messzeiten) -> Zeitbericht | None:
    """Erstellt die beiden Zeitblätter. Ohne Leistungsdaten, etwa im Archiv, entfallen sie."""
    if not messzeiten:
        return None
    tabelle = pandas.DataFrame(messzeiten)
    return Zeitbericht(messzeiten=tabelle, uebersicht=erstelle_uebersicht(tabelle))


def erstelle_uebersicht(tabelle):
    """Zählt je Modell und Variante alle Aufrufe und fasst die regulären Zeiten zusammen."""
    # 1. Jeden Aufruf zweimal aufführen: unter „Gesamt“ und unter seiner Seitenklasse
    # assign kopiert die Tabelle und trägt in der Kopie überall „Gesamt“ ein.
    gesamt = tabelle.assign(seitenklasse="Gesamt")
    # concat hängt beide Tabellen untereinander.
    gruppen = pandas.concat([gesamt, tabelle], ignore_index=True)

    # 2. Zeiten nur bei regulären Aufrufen behalten
    # where lässt den Wert leer, wenn regulaer False ist. Median und Mittelwert übergehen ihn.
    regulaer = gruppen["regulaer"]
    gruppen["antwortzeit"] = gruppen["bis_antwort_sekunden"].where(regulaer)
    gruppen["inferenzzeit"] = gruppen["inferenz_sekunden"].where(regulaer)

    # 3. Je Auffälligkeit eine Spalte mit True und False anlegen
    # isna markiert fehlende Werte, notna vorhandene.
    gruppen["schluessel_fehlen"] = gruppen["fehlende_schluessel"] != ""
    gruppen["aufwaermen_fehlgeschlagen"] = gruppen["aufwaermfehler"].notna()
    gruppen["ohne_grundlast"] = gruppen["gpu_grundlast_mib"].isna()
    gruppen["ohne_spitze"] = gruppen["gpu_spitze_mib"].isna()
    gruppen["mit_cache"] = gruppen["cache"] == "mit"
    gruppen["ohne_cache"] = gruppen["cache"] == "ohne"
    gruppen["cache_unbekannt"] = gruppen["cache"] == "unbekannt"

    # 4. Je Modell, Variante und Seitenklasse zusammenfassen
    # agg berechnet mehrere Kennzahlen auf einmal. Links steht der neue Name, rechts die Spalte
    # und die Rechenart. size zählt die Aufrufe, sum zählt jedes True.
    je_gruppe = gruppen.groupby(["modell", "variante", "seitenklasse"], as_index=False)
    return je_gruppe.agg(
        anzahl=("beleg", "size"),
        regulaer=("regulaer", "sum"),
        fehlschlaege=("fehlschlag", "sum"),
        bis_antwort_median_sekunden=("antwortzeit", "median"),
        bis_antwort_mittelwert_sekunden=("antwortzeit", "mean"),
        inferenz_median_sekunden=("inferenzzeit", "median"),
        inferenz_mittelwert_sekunden=("inferenzzeit", "mean"),
        gpu_spitze_mib=("gpu_spitze_mib", "max"),
        ohne_grundlast=("ohne_grundlast", "sum"),
        ohne_spitze=("ohne_spitze", "sum"),
        schluessel_fehlen=("schluessel_fehlen", "sum"),
        mit_wartezeit=("wartezeit", "sum"),
        aufwaermen_fehlgeschlagen=("aufwaermen_fehlgeschlagen", "sum"),
        mit_cache=("mit_cache", "sum"),
        ohne_cache=("ohne_cache", "sum"),
        cache_unbekannt=("cache_unbekannt", "sum"),
    )
