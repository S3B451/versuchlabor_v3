"""Schreibt Einzelwerte und Übersichten in eine Excel-Datei."""

import pandas


def schreibe_excel(pfad, feldtabelle, je_messung, qualitaetsuebersicht, zeituebersicht):
    """Schreibt die vier Tabellen mit Filtern und gemeinsamen Kennungen."""
    tabellen = {
        "Alle Werte": feldtabelle,
        "Messzeiten": je_messung,
        "Qualitätsübersicht": qualitaetsuebersicht,
        "Zeitübersicht": zeituebersicht,
    }
    # Rechnungswerte wie "=1+1" und Internetadressen sollen unverändert als Text erscheinen.
    optionen = {"options": {"strings_to_formulas": False, "strings_to_urls": False}}
    with pandas.ExcelWriter(pfad, engine="xlsxwriter", engine_kwargs=optionen) as excel:
        # items liefert jeweils den Blattnamen und die zugehörige Tabelle.
        for name, tabelle in tabellen.items():
            tabelle.to_excel(
                excel_writer=excel,
                sheet_name=name,
                index=False,
                autofilter=True,
                # Beim Scrollen bleiben Kopfzeile, Versuch, Modell und Variante sichtbar.
                freeze_panes=(1, 3),
            )
            # autofit passt die Spaltenbreiten an den Inhalt an.
            excel.sheets[name].autofit()
