"""Vergleicht die Urteile mit dem Archiv und prüft Sonderfälle der Auswertung.

Start:  python pruefe_archiv.py
Ollama wird nicht gebraucht. Testdateien entstehen nur in einem temporären Ordner.
"""

import json
import sys

import pandas

import belegauswahl
import dateien
import sonderfaelle
import versuchsplan
from auswerten import bewertung

# 1. Frühere Urteile laden, eine Zeile je Feld
# Ohne keep_default_na=False würde pandas den Text "null" als fehlenden Wert lesen.
tabelle = pandas.read_csv(
    filepath_or_buffer=dateien.ERGEBNISSE / "archiv" / "feldwerte.csv",
    sep=";",
    encoding="utf-8-sig",
    keep_default_na=False,
)

# 2. Jede Kombination aus Modell, Beleg, Variante und Feld muss genau einmal vorkommen.
# Eine doppelte Zeile kann eine fehlende ersetzen. Die Zeilenzahl allein genügt deshalb nicht.
plan = versuchsplan.archiv900
belege = belegauswahl.lade_belege(plan)

# Ein MultiIndex fasst mehrere Spalten zu einem Schlüssel zusammen.
# from_product bildet alle Kombinationen, etwa ("qwen3.5", "SYN-01", "G", "IBAN").
schluesselspalten = ["modell", "beleg", "variante", "feld"]
erwartete_kombinationen = pandas.MultiIndex.from_product(
    [plan.modelle, belege, plan.varianten, bewertung.FELDER], names=schluesselspalten
)
# groupby gruppiert gleiche Schlüssel. size zählt die Zeilen je Gruppe.
gruppen = tabelle.groupby(schluesselspalten)
zeilen_je_kombination = gruppen.size()
vorhandene_kombinationen = zeilen_je_kombination.index

# difference liefert die Schlüssel, die nur auf der linken Seite vorkommen.
fehlende = erwartete_kombinationen.difference(vorhandene_kombinationen)
unerwartete = vorhandene_kombinationen.difference(erwartete_kombinationen)
# Die Auswahl enthält jeden mehrfach vorhandenen Schlüssel einmal.
mehrfach_vorhanden = zeilen_je_kombination > 1
doppelte = vorhandene_kombinationen[mehrfach_vorhanden]
if len(fehlende) + len(unerwartete) + len(doppelte) > 0:
    print("In feldwerte.csv stimmen die Kombinationen aus Modell, Beleg, Variante und Feld nicht.")
    if len(fehlende) > 0:
        print(f"Fehlende Kombinationen: {len(fehlende)}. Beispiel: {fehlende[0]}")
    if len(unerwartete) > 0:
        print(f"Unerwartete Kombinationen: {len(unerwartete)}. Beispiel: {unerwartete[0]}")
    if len(doppelte) > 0:
        print(f"Mehrfach vorhandene Kombinationen: {len(doppelte)}. Beispiel: {doppelte[0]}")
    sys.exit("Prüfe ergebnisse/archiv/feldwerte.csv und den Plan archiv900 vor dem Vergleich.")

# 3. Jedes Feld mit dem heutigen Code neu beurteilen
heutige_urteile = []
# itertuples liefert die Zeilen nacheinander. Spalten heißen dann zeile.beleg oder zeile.feld.
for zeile in tabelle.itertuples():
    messdatei = dateien.ARCHIV / zeile.variante / zeile.modell / f"{zeile.beleg}.json"
    messung = dateien.lade_json(messdatei)
    gelesene_antwort = bewertung.pruefe_messung(
        antwort=messung.get("antwort"),
        fehler=messung.get("fehler"),
        stoppgrund=messung.get("done_reason"),
    )
    # Der Referenzwert steht als JSON-Text in der Tabelle.
    soll = json.loads(zeile.soll)
    urteil = bewertung.beurteile_feld(zeile.feld, soll, gelesene_antwort.ausgabe)
    heutige_urteile.append(urteil)

# 4. Frühere und heutige Urteile vergleichen
# Die Spalte mit den früheren Urteilen heißt in der alten Datei "klasse".
tabelle["heute"] = heutige_urteile
ist_anders = tabelle["klasse"] != tabelle["heute"]
abweichungen = tabelle[ist_anders]

# 5. Ergebnis melden
if abweichungen.empty:
    print(f"Alle {len(tabelle)} Urteile sind gleich geblieben.")
else:
    spalten = ["variante", "modell", "beleg", "feld", "klasse", "heute"]
    print(f"{len(abweichungen)} von {len(tabelle)} Urteilen haben sich geändert.")
    print("Die ersten 20, mit dem früheren Urteil in der Spalte klasse:")
    # Die Auswahl zeigt den Fundort und beide Urteile.
    vergleich = abweichungen[spalten]
    # head begrenzt die Ausgabe auf die ersten 20 Abweichungen.
    erste_abweichungen = vergleich.head(n=20)
    # to_string schreibt die Tabelle als Text. index=False lässt die Zeilennummern weg.
    ausgabetext = erste_abweichungen.to_string(index=False)
    print(ausgabetext)
    # Die 1 zeigt dem aufrufenden Programm, dass die Prüfung fehlgeschlagen ist.
    sys.exit(1)

# 6. Sonderfälle prüfen, die im Archiv fehlen oder dort keinen Unterschied im Urteil machen
# Mit python -O überspringt Python alle assert-Prüfungen.
if not __debug__:
    sys.exit("Für die Sonderfälle bitte python pruefe_archiv.py ohne -O starten.")
sonderfaelle.pruefe_betraege()
sonderfaelle.pruefe_schreibweisen()
sonderfaelle.pruefe_antworten()
sonderfaelle.pruefe_exakte_treffer()
sonderfaelle.pruefe_leistungswerte()
sonderfaelle.pruefe_messzeiten()
sonderfaelle.pruefe_gpu_werte()
sonderfaelle.pruefe_belegauswahl()
sonderfaelle.pruefe_versuchsbedingungen()
sonderfaelle.pruefe_messdateien()
print("Alle Prüfungen der Sonderfälle bestanden.")
