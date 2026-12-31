"""Stellt die Messzeiten je Aufruf dar und fasst sie je Modell und Variante zusammen."""

from dataclasses import dataclass

import pandas

import messwerte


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
    verbindungsversuche: int
    bis_antwort_sekunden: float
    pdf_sekunden: float | None
    ollama_sekunden: float | None
    inferenz_sekunden: float | None
    laden_sekunden: float | None
    eingabe_sekunden: float | None
    ausgabe_sekunden: float | None
    eingabetoken: int | None
    ausgabetoken: int | None
    kontextfenster: int | None
    kontext_prozent: float | None


@dataclass
class Zeitbericht:
    messzeiten: pandas.DataFrame
    uebersicht: pandas.DataFrame


def erstelle_messzeit(messung, gelesene_antwort):
    """Überträgt die Leistungswerte eines Aufrufs in eine Zeile des Blatts Messzeiten."""
    leistung = messung.leistung
    fehlschlag = gelesene_antwort.fehler is not None
    # Nur ungestörte Aufrufe zählen für die Zeitkennzahlen. Ab dem zweiten
    # Verbindungsversuch enthält die Dauer auch die Wartezeit auf Ollama.
    regulaer = not fehlschlag and leistung.verbindungsversuche == 1
    return Messzeit(
        modell=messung.modell,
        variante=messung.variante,
        beleg=messung.beleg,
        seiten=leistung.seiten,
        seitenklasse=bestimme_seitenklasse(leistung.seiten),
        regulaer=regulaer,
        fehlschlag=fehlschlag,
        ursache=gelesene_antwort.fehler,
        verbindungsversuche=leistung.verbindungsversuche,
        bis_antwort_sekunden=leistung.bis_antwort_sekunden,
        pdf_sekunden=leistung.pdf_sekunden,
        ollama_sekunden=berechne_sekunden(leistung.total_duration),
        inferenz_sekunden=berechne_inferenz_sekunden(leistung),
        laden_sekunden=berechne_sekunden(leistung.load_duration),
        eingabe_sekunden=berechne_sekunden(leistung.prompt_eval_duration),
        ausgabe_sekunden=berechne_sekunden(leistung.eval_duration),
        eingabetoken=leistung.prompt_eval_count,
        ausgabetoken=leistung.eval_count,
        kontextfenster=messung.kontextfenster,
        kontext_prozent=berechne_kontext_prozent(leistung, messung.kontextfenster),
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
    belegte_tokens = leistung.prompt_eval_count + leistung.eval_count
    return 100 * belegte_tokens / kontextfenster


def bestimme_seitenklasse(seiten):
    """Ordnet die Seitenzahl einer Gruppe zu. Zwei und drei Seiten gehören zu „2–3“."""
    if seiten == 1:
        return "1"
    if seiten <= 3:
        return "2–3"
    if seiten <= 10:
        return "4–10"
    return "über 10"


def erstelle_zeitbericht(messzeiten):
    """Erstellt die Tabellen für die Blätter Messzeiten und Zeitübersicht."""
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

    # 3. Je Modell, Variante und Seitenklasse zusammenfassen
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
    )
