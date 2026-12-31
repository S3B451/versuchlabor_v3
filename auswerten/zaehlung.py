"""Zählt die Treffer und bringt die Varianten in eine Reihenfolge."""

import pandas


def erstelle_rangliste(plan, tabelle, vollstaendig):
    """Zählt je Variante die Treffer und sortiert nur bei vollständigen Läufen nach Erfolg."""
    # Die Rangliste beginnt als leere Tabelle und bekommt eine Spalte nach der anderen.
    # pandas ordnet die Werte dabei über den Namen der Variante zu.
    rangliste = pandas.DataFrame()

    # 1. Alle Felder zählen
    # groupby fasst alle Zeilen derselben Variante zusammen.
    je_variante = tabelle.groupby("variante")
    # sum zählt die Zeilen, in denen True steht. count zählt alle Zeilen.
    rangliste["richtig"] = je_variante["richtig"].sum()
    rangliste["felder"] = je_variante["richtig"].count()

    # 2. Nur die Felder zählen, für die es einen Referenzwert gibt
    # notna markiert die Zeilen mit einem vorhandenen Referenzwert.
    ist_befuellt = tabelle["soll"].notna()
    # Die Auswahl behält nur die markierten Zeilen.
    befuellte_felder = tabelle[ist_befuellt]
    befuellt_je_variante = befuellte_felder.groupby("variante")
    rangliste["befuellt_richtig"] = befuellt_je_variante["richtig"].sum()
    rangliste["befuellt"] = befuellt_je_variante["richtig"].count()

    # 3. Werte zählen, die ohne Vereinheitlichen gleich sind
    rangliste["exakt"] = je_variante["exakt"].sum()

    # 4. Messungen zählen, bei denen alle acht Felder richtig sind
    # Derselbe Beleg zählt für jedes Modell als eigene Messung.
    je_messung = tabelle.groupby(["variante", "modell", "beleg"])
    # all liefert nur dann True, wenn jedes Feld dieser Messung richtig ist.
    alle_felder_richtig = je_messung["richtig"].all()
    # Die zweite Gruppierung fasst alle Messungen derselben Variante zusammen.
    messungen_je_variante = alle_felder_richtig.groupby("variante")
    # sum zählt nur die Messungen mit acht richtigen Feldern.
    rangliste["messungen_komplett"] = messungen_je_variante.sum()
    # count zählt hier jede Messung einmal, auch wenn sie einen Fehler enthält.
    rangliste["gemessen"] = messungen_je_variante.count()

    # 5. Auch Varianten ohne Messungen in der Reihenfolge des Plans anzeigen
    # reindex ergänzt fehlende Zeilen. Die bisherigen Spalten enthalten nur Anzahlen.
    variantenuebersicht = rangliste.reindex(plan.varianten, fill_value=0)
    variantenuebersicht["geplant"] = len(plan.modelle) * len(plan.belege)
    # Ohne Messung teilt pandas hier 0 durch 0. Die Quote bleibt dann offen.
    # Null Prozent bedeutet dagegen, dass von den geprüften Feldern keines richtig war.
    trefferanteil = variantenuebersicht["richtig"] / variantenuebersicht["felder"]
    variantenuebersicht["quote_prozent"] = trefferanteil * 100

    # 6. Mittlere Dauer bestimmen
    # Jede Dauer steht achtmal in der Tabelle, einmal je Feld. Alle Messungen
    # zählen dadurch gleich oft. Der Median bleibt derselbe wie bei einer Zeile je Messung.
    # median nimmt die Mitte der sortierten Zeiten und lässt fehlende Zeiten aus.
    variantenuebersicht["sekunden_median"] = je_variante["sekunden"].median()

    # 7. Nur bei gleicher Vergleichsgrundlage eine Rangfolge bilden
    if not vollstaendig:
        return variantenuebersicht.round(decimals=2)

    # Bei Gleichstand entscheidet jeweils die nächste Spalte.
    reihenfolge = ["richtig", "befuellt_richtig", "messungen_komplett", "exakt"]
    nach_erfolg = variantenuebersicht.sort_values(reihenfolge, ascending=False)
    return nach_erfolg.round(decimals=2)
