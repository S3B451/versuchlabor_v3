"""Zählt die Treffer je Rechnung und fasst sie je Modell und Variante zusammen."""

GRUPPE = ["versuch", "modell", "variante"]
MESSUNG = GRUPPE + ["beleg"]


def zaehle_je_beleg(feldtabelle):
    """Fasst die acht Feldurteile eines Modellaufrufs zusammen."""
    # notna markiert Felder mit Referenzwert. & verlangt, dass beide Bedingungen zutreffen.
    befuellt = feldtabelle["soll"].notna()
    befuellt_richtig = befuellt & feldtabelle["richtig"]
    felder = feldtabelle.assign(befuellt=befuellt, befuellt_richtig=befuellt_richtig)

    # groupby hält Messungen desselben Belegs auseinander. sort=False bewahrt die Reihenfolge.
    # agg zählt mit sum die Treffer und mit size alle Felder, auch bei Fehlschlägen.
    # all ist nur dann wahr, wenn alle acht Felder richtig sind.
    je_messung = felder.groupby(MESSUNG, as_index=False, sort=False)
    return je_messung.agg(
        richtig=("richtig", "sum"),
        felder=("feld", "size"),
        befuellt_richtig=("befuellt_richtig", "sum"),
        befuellt=("befuellt", "sum"),
        exakt=("exakt", "sum"),
        komplett=("richtig", "all"),
    )


def erstelle_uebersicht(je_beleg, geplant):
    """Zählt je Versuch, Modell und Variante die Treffer und die gemessenen Belege."""
    je_gruppe = je_beleg.groupby(GRUPPE, as_index=False, sort=False)
    uebersicht = je_gruppe.agg(
        richtig=("richtig", "sum"),
        felder=("felder", "sum"),
        befuellt_richtig=("befuellt_richtig", "sum"),
        befuellt=("befuellt", "sum"),
        exakt=("exakt", "sum"),
        messungen_komplett=("komplett", "sum"),
        gemessen=("beleg", "size"),
    )
    uebersicht["geplant"] = geplant
    # Bei einem Zwischenstand zählen nur die Felder der bereits gemessenen Belege.
    quote = 100 * uebersicht["richtig"] / uebersicht["felder"]
    uebersicht["quote_prozent"] = quote.round(2)
    return uebersicht
