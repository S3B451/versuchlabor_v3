"""Zählt die Treffer und bringt die Varianten in eine Reihenfolge."""

import pandas


def erstelle_rangliste(tabelle, geplant):
    """Fasst alle Modelle je Variante zusammen und sortiert nach der Trefferquote."""
    # Beim Einfügen einer Spalte ordnet pandas jeden Wert über den Variantennamen seiner Zeile zu.
    rangliste = pandas.DataFrame()

    # 1. Auch eine unbrauchbare Antwort geht mit acht Feldern und null Treffern ein.
    # groupby bildet hier eine Gruppe je Variante, unabhängig vom Modell.
    je_variante = tabelle.groupby("variante")
    # sum zählt jedes True. count zählt hier sowohl True als auch False.
    rangliste["richtig"] = je_variante["richtig"].sum()
    rangliste["felder"] = je_variante["richtig"].count()

    # 2. Felder mit einem Referenzwert getrennt zählen
    # notna markiert die Zeilen mit einem vorhandenen Referenzwert.
    ist_befuellt = tabelle["soll"].notna()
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
    # Nach all gibt es einen Wert je Messung. Diese Werte nach Variante gruppieren.
    messungen_je_variante = alle_felder_richtig.groupby("variante")
    rangliste["messungen_komplett"] = messungen_je_variante.sum()
    # count zählt hier jede Messung einmal, auch wenn sie einen Fehler enthält.
    rangliste["gemessen"] = messungen_je_variante.count()
    rangliste["geplant"] = geplant

    # 5. Die Quote bezieht sich auf die bisher bewerteten Felder, auch bei offenen Belegen.
    trefferanteil = rangliste["richtig"] / rangliste["felder"]
    rangliste["quote_prozent"] = trefferanteil * 100

    # 6. Median aller vorhandenen Ollama-Gesamtdauern je Variante bestimmen
    # Jede Dauer steht achtmal in der Tabelle. Das ändert den Median nicht.
    # median überspringt fehlende Zeiten. Nur die Zeitübersicht filtert gestörte Aufrufe.
    rangliste["sekunden_median"] = je_variante["sekunden"].median()

    # 7. Die beste Quote zuerst. Bei Gleichstand entscheidet jeweils die nächste Spalte.
    reihenfolge = ["quote_prozent", "befuellt_richtig", "messungen_komplett", "exakt"]
    nach_erfolg = rangliste.sort_values(reihenfolge, ascending=False)
    return nach_erfolg.round(decimals=2)
