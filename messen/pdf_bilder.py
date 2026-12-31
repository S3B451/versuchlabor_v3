"""Wandelt Belege in Bilder um, denn die Modelle lesen keine PDF-Dateien."""

import pymupdf


def wandle_beleg_um(pdf_datei, aufloesung_dpi) -> list[bytes]:
    """Liefert je Seite des Belegs den Inhalt einer PNG-Datei."""
    bilder = []
    # with schließt die Datei am Ende des Blocks, auch bei einem Fehler.
    with pymupdf.open(pdf_datei) as pdf:
        for seite in pdf:
            # get_pixmap zeichnet die Seite als Bild. tobytes liefert es als PNG.
            bild = seite.get_pixmap(dpi=aufloesung_dpi)
            bilder.append(bild.tobytes("png"))
    return bilder
