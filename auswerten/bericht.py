"""Schreibt die Ergebnisse als Excel-Datei und als Diagramme."""

import matplotlib.pyplot as plt
import pandas
import seaborn


def schreibe_excel(pfad, rangliste, tabelle, zeittabelle, zeituebersicht):
    """Schreibt die Qualitätsauswertung und die Messzeiten in eine Arbeitsmappe."""
    # 1. Falsche Felder für das Fehlerblatt auswählen
    ist_richtig = tabelle["richtig"]
    # ~ kehrt in der ganzen Spalte True und False um.
    ist_falsch = ~ist_richtig
    # pandas übernimmt nur die Zeilen, die jetzt mit True markiert sind.
    falsche_felder = tabelle[ist_falsch]

    # 2. Die Tabellen in eine Arbeitsmappe schreiben
    # Eine Rechnungsnummer wie "=1+1" soll als Modelltext in der Zelle stehen.
    # engine_kwargs reicht diese Einstellung an XlsxWriter weiter.
    optionen = {"options": {"strings_to_formulas": False, "strings_to_urls": False}}
    # with speichert und schließt die Datei am Ende des Blocks.
    with pandas.ExcelWriter(pfad, engine="xlsxwriter", engine_kwargs=optionen) as excel:
        # index=False lässt die Zeilennummern weg. autofilter=True setzt Filterpfeile.
        rangliste.to_excel(excel_writer=excel, sheet_name="Rangliste", autofilter=True)
        falsche_felder.to_excel(
            excel_writer=excel, sheet_name="Fehler", index=False, autofilter=True
        )
        tabelle.to_excel(excel_writer=excel, sheet_name="Alle Werte", index=False, autofilter=True)
        # freeze_panes hält die Kopfzeile und die ersten drei Spalten beim Scrollen fest.
        zeittabelle.to_excel(
            excel_writer=excel,
            sheet_name="Messzeiten",
            index=False,
            autofilter=True,
            freeze_panes=(1, 3),
        )
        zeituebersicht.to_excel(
            excel_writer=excel,
            sheet_name="Zeitübersicht",
            index=False,
            autofilter=True,
            freeze_panes=(1, 3),
        )

        # 3. Die Spaltenbreiten auf jedem Blatt anpassen
        # autofit passt die Spaltenbreite an den Inhalt an.
        for blatt in excel.sheets.values():
            blatt.autofit()


def zeichne_rangliste(pfad, rangliste):
    """Zeichnet einen Balken je Variante."""
    # 1. Hinter jeder Variante den Umfang nennen, zum Beispiel "G (60 von 60)"
    beschriftungen = []
    # itertuples liefert eine Zeile je Variante. Index enthält den Variantennamen.
    for zeile in rangliste.itertuples():
        beschriftungen.append(f"{zeile.Index} ({zeile.gemessen} von {zeile.geplant})")

    # 2. Die Trefferquote als Prozentwert zeigen
    # Die Höhe wächst mit der Anzahl der Varianten. Beide Angaben sind Zoll.
    hoehe_zoll = 1.2 + 0.4 * len(rangliste)
    plt.figure(figsize=(8, hoehe_zoll))
    diagramm = seaborn.barplot(
        x=rangliste["quote_prozent"],
        y=beschriftungen,
        order=beschriftungen,
        color="#257de0",
        width=0.6,
    )
    # containers[0] enthält die Balken der ersten und hier einzigen Datenreihe.
    balken = diagramm.containers[0]
    # bar_label schreibt den Wert neben jeden Balken. %.1f bedeutet eine Nachkommastelle.
    diagramm.bar_label(balken, fmt="%.1f %%", padding=4)
    titel = "Richtige Felder je Variante (gemessene von geplanten Messungen)"
    # Die Achse reicht bis 110, damit neben einem vollen Balken Platz für den Wert ist.
    diagramm.set(title=titel, xlabel="Prozent", ylabel="", xlim=(0, 110))
    # despine entfernt den Rahmen oben und rechts.
    seaborn.despine()
    speichere_diagramm(pfad)


def zeichne_felder(pfad, tabelle, variante, geplante_belege):
    """Zählt die Treffer je Modell und Feld und zeigt sie für eine Variante als Farbkarte."""
    # 1. Je Modell die bereits gemessenen Belege der Variante zählen
    gehoert_zur_variante = tabelle["variante"] == variante
    auswahl = tabelle[gehoert_zur_variante]
    # groupby trennt die Modelle. Bei einem Zwischenstand können sie unterschiedlich weit sein.
    je_modell = auswahl.groupby("modell")
    # nunique zählt je Modell jeden Beleg nur einmal.
    belege_je_modell = je_modell["beleg"].nunique()

    # 2. Treffer je Modell und Feld zählen
    # pivot_table legt für jedes Modell eine Zeile und für jedes Feld eine Spalte an.
    # sum zählt in jeder Zelle die richtigen Felder. sort=False erhält die Reihenfolge.
    treffer = auswahl.pivot_table(
        index="modell", columns="feld", values="richtig", aggfunc="sum", sort=False
    )

    # 3. Absolute Trefferzahlen zeigen. Die Farbskala reicht bis zur geplanten Belegzahl.
    beschriftungen = []
    for modell in treffer.index:
        anzahl = belege_je_modell[modell]
        beschriftungen.append(f"{modell} ({anzahl} von {geplante_belege})")
    # Jedes weitere Modell braucht eine zusätzliche Zeile mit einem halben Zoll Höhe.
    hoehe_zoll = 1.8 + 0.5 * len(treffer)
    plt.figure(figsize=(11, hoehe_zoll))
    # annot schreibt die Trefferzahl in jedes Kästchen, fmt="d" schreibt sie als ganze Zahl.
    diagramm = seaborn.heatmap(
        data=treffer,
        annot=True,
        fmt="d",
        cmap="Blues",
        vmin=0,
        vmax=geplante_belege,
        yticklabels=beschriftungen,
        linewidths=2,
        cbar=False,
    )
    titel = f"Variante {variante} · Treffer je Feld (gemessene von geplanten Belegen)"
    diagramm.set(title=titel, xlabel="", ylabel="")
    plt.yticks(rotation=0)
    plt.xticks(rotation=30, ha="right")
    speichere_diagramm(pfad)


def speichere_diagramm(pfad):
    """Speichert das aktuelle Diagramm als Bild und schließt es."""
    # bbox_inches="tight" schneidet leere Ränder ab.
    plt.savefig(pfad, dpi=150, bbox_inches="tight")
    # Ohne close bliebe jedes Diagramm im Speicher.
    plt.close()
