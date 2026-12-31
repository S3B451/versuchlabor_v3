"""Prüft an ausgewählten Fällen, ob Auswertung, Belegauswahl und Neustart noch stimmen.

Start:  python sonderfaelle.py
Ollama wird nicht gebraucht. Testdateien entstehen nur in einem temporären Ordner.
"""

import json
import shutil
from contextlib import redirect_stdout
from dataclasses import asdict, replace
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pymupdf

import belegauswahl
import dateien
import messwerte
import versuchsplan
from auswerten import ablauf, bewertung, grafikspeicher, laden, normalisierung, zeiten
from messen import anfragebau, laufumgebung, ollama_aufruf

# fromkeys legt für jedes Feld einen Schlüssel mit dem Wert None an. Damit fehlt kein Feld.
VOLLSTAENDIGE_ANTWORT = json.dumps(dict.fromkeys(bewertung.FELDER))


def pruefe_betraege():
    """Prüft Vorzeichen, Tausenderpunkte und die Genauigkeit von JSON-Zahlen."""
    # assert beendet die Prüfung an der ersten Zeile, deren Bedingung nicht stimmt.
    assert normalisierung.vereinheitliche_betrag("1.234,50 €") == "1234.50"
    assert normalisierung.vereinheitliche_betrag("€ -491,05") == "-491.05"
    assert normalisierung.vereinheitliche_betrag("10047.6") == "10047.60"
    assert normalisierung.vereinheitliche_betrag("1,234.50 EUR") == "1234.50"
    assert normalisierung.vereinheitliche_betrag("18.445,-") == "18445.00"
    assert normalisierung.vereinheitliche_betrag("132,69 + 19 %") == "132,69 + 19 %"

    # Die Anführungszeichen in der Antwort entscheiden über die Bedeutung des Punkts.
    als_text = bewertung.lies_antwort('{"Betrag_Brutto": "18.445"}')
    als_zahl = bewertung.lies_antwort('{"Betrag_Brutto": 18.445}')
    assert normalisierung.vereinheitliche_betrag(als_text.ausgabe["Betrag_Brutto"]) == "18445.00"
    assert normalisierung.vereinheitliche_betrag(als_zahl.ausgabe["Betrag_Brutto"]) == "18.445"

    # Mit float ginge die letzte Ziffer verloren. Das ergäbe einen falschen Treffer.
    gelesene_antwort = bewertung.lies_antwort('{"Betrag_Brutto": 132.690000000000003}')
    urteil = bewertung.beurteile_feld("Betrag_Brutto", "132.69", gelesene_antwort.ausgabe)
    assert urteil == bewertung.FALSCHER_INHALT


def pruefe_schreibweisen():
    """Prüft Kalendertage, Namen und mehrfach angegebene Konten."""
    assert normalisierung.vereinheitliche_datum("8. Juli 2026") == "08.07.2026"
    assert normalisierung.vereinheitliche_datum("2026-07-08") == "08.07.2026"
    assert normalisierung.vereinheitliche_datum("29.02.24") == "29.02.2024"
    assert normalisierung.vereinheitliche_datum("29.02.23") == "29.02.23"
    assert normalisierung.vereinheitliche_datum("08.07/26") == "08.07/26"
    assert normalisierung.vereinheitliche_namen("Groß  GmbH") == "gross gmbh"

    # \n steht für einen Zeilenumbruch. Beide Einträge für DE12 müssen erhalten bleiben.
    ibans = ["de34", "de\n12", "DE 12"]
    assert normalisierung.vereinheitliche_ibans(ibans) == ["DE12", "DE12", "DE34"]

    # Jedes Feld muss bei seiner Regel ankommen. Rechnungsnummern bleiben unverändert.
    assert normalisierung.vereinheitliche("Betrag_Brutto", "12,5") == "12.50"
    assert normalisierung.vereinheitliche("Leistungsdatum_von", "08.07.26") == "08.07.2026"
    assert normalisierung.vereinheitliche("IBAN", ["de 12"]) == ["DE12"]
    assert normalisierung.vereinheitliche("Rechnungsteller", "GROSS") == "gross"
    assert normalisierung.vereinheitliche("Rechnungsnummer", "re 08.07.26") == "re 08.07.26"


def pruefe_antworten():
    """Unterscheidet fehlende Felder, leere Werte und unbrauchbare Antworten."""
    assert bewertung.beurteile_feld("IBAN", None, {}) == bewertung.TECHNISCH_FEHLEND
    assert bewertung.beurteile_feld("IBAN", None, {"IBAN": None}) == bewertung.RICHTIG_LEER
    assert bewertung.beurteile_feld("IBAN", None, {"IBAN": []}) == bewertung.ZUSAETZLICH_BEFUELLT

    unbrauchbare_antworten = [
        '{"IBAN": "DE12", "IBAN": null}',  # Doppelter Schlüssel
        '{"Betrag_Brutto": NaN}',  # Ungültige JSON-Zahl
        "[",  # Abgebrochene Antwort
        "[]",  # Liste statt Objekt
    ]
    for antwort in unbrauchbare_antworten:
        gelesene_antwort = bewertung.lies_antwort(antwort)
        # Hinter dem Komma steht der Text, den Python bei einem Fehlschlag anzeigt.
        assert gelesene_antwort.fehler is not None, antwort
        assert gelesene_antwort.ausgabe == {}, antwort

    # Auch eine lesbare Teilantwort darf am Tokenlimit keinen Treffer erhalten.
    teilantwort = bewertung.pruefe_messung(
        antwort='{"IBAN": null}', fehler=None, stoppgrund="length"
    )
    assert teilantwort.fehler == "Tokenlimit erreicht"
    assert teilantwort.ausgabe == {}


def pruefe_exakte_treffer():
    """Unterscheidet bei SYN-01 exakte Treffer von Treffern nach dem Vereinheitlichen."""
    # 1. Beide Referenzwerte für den Leistungszeitraum sind leer. Das Modell liefert nur einen.
    messung = laden.GespeicherteMessung(
        modell="testmodell",
        beleg="SYN-01",
        variante="G",
        antwort='{"Leistungsdatum_von": null, "Betrag_Brutto": 132.69}',
        stoppgrund="stop",
        fehler=None,
        sekunden=None,
        leistung=messwerte.Leistung(),
        kontextfenster=None,
    )

    # 2. Jeden Vergleich über seinen Feldnamen nachschlagen
    je_feld = {}
    gelesene_antwort = bewertung.lies_antwort(messung.antwort)
    for vergleich in ablauf.vergleiche_felder(
        versuchsplan.funktionstest, messung, gelesene_antwort
    ):
        je_feld[vergleich.feld] = vergleich
    assert je_feld["Leistungsdatum_von"].exakt
    assert not je_feld["Leistungsdatum_bis"].exakt

    # Die Referenz enthält den Text "132.69". Die Zahl stimmt erst nach dem Vereinheitlichen.
    assert je_feld["Betrag_Brutto"].richtig
    assert not je_feld["Betrag_Brutto"].exakt


def erstelle_testmessung(antwort) -> laden.GespeicherteMessung:
    """Simuliert einen ungestörten Aufruf für drei Seiten, der zwei Sekunden dauert."""
    leistung = messwerte.Leistung(
        beginn="2026-12-31T12:00:00+01:00",
        ende="2026-12-31T12:00:02+01:00",
        seiten=3,
        aufwaermfehler=None,
        verbindungsversuche=1,
        pdf_sekunden=0.3,
        aufruf_sekunden=1.6,
        bis_antwort_sekunden=2,
        total_duration=1_500_000_000,
        load_duration=500_000_000,
        prompt_eval_duration=700_000_000,
        eval_duration=300_000_000,
        prompt_eval_count=150,
        eval_count=50,
        prompt_eval_cached_count=0,
    )
    return laden.GespeicherteMessung(
        modell="testmodell",
        beleg="SYN-01",
        variante="G",
        antwort=antwort,
        stoppgrund="stop",
        fehler=None,
        sekunden=1.5,
        leistung=leistung,
        kontextfenster=1000,
    )


def erstelle_testzeit(messung) -> zeiten.Messzeit:
    """Prüft die Antwort und erstellt die Zeitzeile wie bei einer echten Auswertung."""
    gelesene_antwort = bewertung.pruefe_messung(
        antwort=messung.antwort, fehler=messung.fehler, stoppgrund=messung.stoppgrund
    )
    ohne_gpu = grafikspeicher.Speicherbelegung(grundlast_mib=None, spitze_mib=None)
    return zeiten.erstelle_messzeit(messung, gelesene_antwort, ohne_gpu)


def speichere_testmessung(plan, messung):
    """Speichert die Messung im selben Format wie ollama_aufruf.Messung."""
    messinhalt = {
        "anfrage": {"options": {"num_ctx": messung.kontextfenster}},
        "antwort": messung.antwort,
        "stoppgrund": messung.stoppgrund,
        "fehler": messung.fehler,
        "sekunden": messung.sekunden,
        "leistung": asdict(messung.leistung),
    }
    messdatei = dateien.bestimme_messdatei(
        plan=plan, modell=messung.modell, beleg=messung.beleg, variante=messung.variante
    )
    dateien.speichere_json(messdatei, messinhalt)


def pruefe_leistungswerte():
    """Prüft, dass alle Werte einer Messung das Speichern und Laden unverändert überstehen."""
    messung = erstelle_testmessung(VOLLSTAENDIGE_ANTWORT)
    messung.leistung.aufwaermfehler = "Timeout"
    plan = replace(versuchsplan.funktionstest, modelle=[messung.modell])
    # patch.object ersetzt den Ordner für die Läufe nur innerhalb dieses Blocks.
    with TemporaryDirectory() as testordner, patch.object(dateien, "LAEUFE", Path(testordner)):
        speichere_testmessung(plan, messung)
        # Zwei Dataclasses sind gleich, wenn alle ihre Werte gleich sind.
        assert laden.lade_messungen(plan, [messung.beleg]) == [messung]


def pruefe_messzeiten():
    """Prüft, welche Aufrufe in die Zeitkennzahlen eingehen."""
    # 1. Ein ungestörter Aufruf zählt.
    ungestoert = erstelle_testzeit(erstelle_testmessung(VOLLSTAENDIGE_ANTWORT))
    assert ungestoert.regulaer
    assert ungestoert.seitenklasse == "2–3"
    assert ungestoert.inferenz_sekunden == 1
    assert ungestoert.kontext_prozent == 20
    assert ungestoert.cache == "ohne"

    # 2. Jede dieser sechs Störungen schließt einen Aufruf aus.
    timeout = erstelle_testmessung(None)
    timeout.fehler = "Timeout"
    timeout.leistung.prompt_eval_cached_count = None
    tokenlimit = erstelle_testmessung(VOLLSTAENDIGE_ANTWORT)
    tokenlimit.stoppgrund = "length"
    tokenlimit.leistung.prompt_eval_cached_count = 5
    ungueltiges_json = erstelle_testmessung("[")
    fehlende_schluessel = erstelle_testmessung("{}")
    mit_wartezeit = erstelle_testmessung(VOLLSTAENDIGE_ANTWORT)
    mit_wartezeit.leistung.verbindungsversuche = 2
    schlecht_aufgewaermt = erstelle_testmessung(VOLLSTAENDIGE_ANTWORT)
    schlecht_aufgewaermt.leistung.aufwaermfehler = "Timeout"

    messzeiten = [ungestoert]
    for messung in [
        timeout,
        tokenlimit,
        ungueltiges_json,
        fehlende_schluessel,
        mit_wartezeit,
        schlecht_aufgewaermt,
    ]:
        # Die auffällige Dauer würde den Median verändern, wenn der Aufruf doch zählte.
        messung.leistung.bis_antwort_sekunden = 90
        messzeit = erstelle_testzeit(messung)
        assert not messzeit.regulaer, messung
        messzeiten.append(messzeit)

    # 3. Die Übersicht nennt alle sieben Aufrufe. Die Zeiten stammen nur vom ungestörten.
    zeitbericht = zeiten.erstelle_zeitbericht(messzeiten)
    assert len(zeitbericht.messzeiten) == 7
    # set_index erlaubt die Auswahl einer Zeile über ihre Seitenklasse.
    je_klasse = zeitbericht.uebersicht.set_index("seitenklasse")
    gesamt = je_klasse.loc["Gesamt"]
    assert gesamt["anzahl"] == 7
    assert gesamt["regulaer"] == 1
    assert gesamt["fehlschlaege"] == 3
    assert gesamt["schluessel_fehlen"] == 1
    assert gesamt["mit_wartezeit"] == 1
    assert gesamt["aufwaermen_fehlgeschlagen"] == 1
    assert gesamt["bis_antwort_median_sekunden"] == 2
    assert gesamt["mit_cache"] == 1
    assert gesamt["cache_unbekannt"] == 1
    assert gesamt["ohne_spitze"] == 7


def pruefe_gpu_werte():
    """Prüft, welche Proben des Grafikspeichers zu einem Aufruf gehören."""
    leistung = erstelle_testmessung(VOLLSTAENDIGE_ANTWORT).leistung
    plan = versuchsplan.funktionstest
    with TemporaryDirectory() as testordner, patch.object(dateien, "LAEUFE", Path(testordner)):
        ordner = dateien.bestimme_laufordner(plan)
        ordner.mkdir()

        # 1. Ohne Aufzeichnung bleiben beide Werte offen.
        ohne_proben = grafikspeicher.lade_proben(plan)
        belegung = grafikspeicher.bestimme_speicherbelegung(ohne_proben, leistung)
        assert belegung.grundlast_mib is None
        assert belegung.spitze_mib is None

        # 2. Der Aufruf dauert von 12:00:00 bis 12:00:02. Von den beiden Proben davor zeigt die
        # spätere die Grundlast. Die letzte Probe liegt knapp hinter dem Aufruf und zählt nicht.
        (ordner / "gpu_test.csv").write_text(
            "2026/12/31 11:59:59.800, 100, 8192\n"
            "2026/12/31 11:59:59.900, 200, 8192\n"
            "2026/12/31 12:00:00.000, 500, 8192\n"
            "2026/12/31 12:00:02.000, 800, 8192\n"
            "2026/12/31 12:00:02.001, 900, 8192\n",
            encoding="utf-8",
        )
        proben = grafikspeicher.lade_proben(plan)
        belegung = grafikspeicher.bestimme_speicherbelegung(proben, leistung)
        assert belegung.grundlast_mib == 200
        assert belegung.spitze_mib == 800


def pruefe_belegauswahl():
    """Prüft die feste Reihenfolge beim Neustart und beim reinen Auswerten."""
    mit_nummern = replace(versuchsplan.funktionstest, belege=[4, 11, 20])
    assert belegauswahl.bestimme_belegnamen(mit_nummern) == ["SYN-04", "SYN-11", "SYN-20"]
    with TemporaryDirectory() as testordner:
        # 1. Zwei beliebig benannte Belege in einem eigenen Batch anlegen
        ordner = Path(testordner)
        plan = replace(versuchsplan.funktionstest, name="testlauf", batch="test", belege=None)
        pdfs = ordner / plan.batch / "belege"
        referenzen = ordner / plan.batch / "referenzen"
        pdfs.mkdir(parents=True)
        referenzen.mkdir()
        beispiel_pdf = dateien.SYNTHETISCHE_BELEGE / "SYN-01.pdf"
        for beleg in ["Z 12", "A.01"]:
            shutil.copyfile(beispiel_pdf, pdfs / f"{beleg}.pdf")
            # touch legt eine leere Datei an. Beim Messen darf niemand die Referenzwerte lesen.
            (referenzen / f"{beleg}.json").touch()

        # 2. patch ersetzt die Ordner nur innerhalb dieses Blocks.
        with patch.multiple(dateien, EINGABEN=ordner, LAEUFE=ordner / "laeufe"):
            assert "keine Belegauswahl" in lies_abbruch(belegauswahl.lade_belege, plan)
            erwartet = ["A.01", "Z 12"]
            assert belegauswahl.lege_belege_fest(plan) == erwartet
            shutil.copyfile(beispiel_pdf, pdfs / "Neu.pdf")
            assert belegauswahl.lege_belege_fest(plan) == erwartet

            # 3. Andere Belege unter demselben Plannamen stoppen den Lauf.
            weniger_belege = replace(plan, belege=["A.01"])
            anderer_batch = replace(plan, batch="synthetisch")
            for geaendert in [weniger_belege, anderer_batch]:
                meldung = lies_abbruch(belegauswahl.lege_belege_fest, geaendert)
                assert "anderen Belegen" in meldung

            # 4. Alle fehlerhaften Eingaben erscheinen in einer Meldung. Nichts wird gespeichert.
            (pdfs / "Kaputt.pdf").write_bytes(b"keine PDF")
            with pymupdf.open(beispiel_pdf) as pdf:
                pdf.save(
                    pdfs / "Geheim.pdf",
                    encryption=pymupdf.PDF_ENCRYPT_AES_256,
                    user_pw="geheim",
                    owner_pw="geheim",
                )
            fehlerplan = replace(
                plan,
                name="fehlerlauf",
                modelle=["qwen3.5", "qwen3.5"],
                varianten=["G", "I", "G"],
                belege=["A.01", "a.01", "Neu", "Kaputt", "Geheim", "Fehlt"],
            )
            startfehler = lies_abbruch(belegauswahl.lege_belege_fest, fehlerplan)
            assert "Modell doppelt: qwen3.5" in startfehler
            assert "Variante doppelt: G" in startfehler
            assert "Beleg doppelt: a.01" in startfehler
            assert f"Datei fehlt: {referenzen / 'Neu.json'}" in startfehler
            assert f"PDF beschädigt: {pdfs / 'Kaputt.pdf'}" in startfehler
            assert f"PDF mit Passwort: {pdfs / 'Geheim.pdf'}" in startfehler
            assert f"Datei fehlt: {pdfs / 'Fehlt.pdf'}" in startfehler
            assert not (ordner / "laeufe" / "fehlerlauf").exists()

            # 5. Die Auswertung braucht auch nach dem Verschieben der PDFs nur die Auswahl.
            pdfs.rename(ordner / "verschoben")
            assert belegauswahl.lade_belege(plan) == erwartet


def lies_abbruch(funktion, *argumente) -> str:
    """Ruft die Funktion auf und liefert ihre Meldungen. Ohne Abbruch bleibt der Text leer."""
    # Der Stern sammelt alle weiteren Angaben und gibt sie unten einzeln an die Funktion weiter.
    with redirect_stdout(StringIO()) as meldungen:
        # sys.exit löst SystemExit aus. Der Text dahinter erscheint sonst erst am Programmende.
        try:
            funktion(*argumente)
        except SystemExit as abbruch:
            return f"{meldungen.getvalue()}{abbruch}"
    return ""


def vergleiche_bedingungen(plan):
    """Vergleicht den Plan mit dem begonnenen Lauf, wie es messe_modelle beim Start tut."""
    anfragen = anfragebau.erstelle_anfragen(plan)
    laufumgebung.pruefe_versuchsbedingungen(plan, ["SYN-01"], anfragen)


def pruefe_versuchsbedingungen():
    """Prüft, dass ein Lauf nur unter unveränderten Bedingungen weitergeht."""
    plan = replace(versuchsplan.funktionstest, name="testlauf")
    modellangaben = {"digest": "alt", "size": 1, "size_vram": 1}
    with TemporaryDirectory() as testordner, patch.object(dateien, "LAEUFE", Path(testordner)):
        # 1. Beim ersten Start gibt es nichts zu vergleichen.
        assert lies_abbruch(vergleiche_bedingungen, plan) == ""

        # 2. Ein begonnener Lauf mit einer Messung darf unverändert weitergehen.
        umgebung = {
            "aufloesung_dpi": plan.aufloesung_dpi,
            "zeitlimit_sekunden": plan.zeitlimit_sekunden,
            "modelle": {"qwen3.5": modellangaben},
        }
        dateien.speichere_json(dateien.bestimme_umgebungsdatei(plan), umgebung)
        messdatei = dateien.bestimme_messdatei(
            plan=plan, modell="qwen3.5", beleg="SYN-01", variante="G"
        )
        messinhalt = {"anfrage": anfragebau.erstelle_anfrage("qwen3.5", "G"), "antwort": "{}"}
        dateien.speichere_json(messdatei, messinhalt)
        assert lies_abbruch(vergleiche_bedingungen, plan) == ""

        # 3. Auflösung und Zeitlimit müssen gleich bleiben.
        andere_aufloesung = replace(plan, aufloesung_dpi=300)
        assert "jetzt 300 DPI" in lies_abbruch(vergleiche_bedingungen, andere_aufloesung)
        anderes_zeitlimit = replace(plan, zeitlimit_sekunden=60)
        assert "jetzt 60 s" in lies_abbruch(vergleiche_bedingungen, anderes_zeitlimit)

        # 4. Ein geänderter Prompt stoppt den Lauf, eine beschädigte Messdatei nicht.
        messinhalt["anfrage"] = "Anfrage mit altem Prompt"
        dateien.speichere_json(messdatei, messinhalt)
        assert "qwen3.5, Variante G" in lies_abbruch(vergleiche_bedingungen, plan)
        messdatei.write_text("{", encoding="utf-8")
        assert lies_abbruch(vergleiche_bedingungen, plan) == ""

        # 5. Ein aktualisiertes Modell hat einen anderen Digest. patch.object ersetzt nur
        # innerhalb dieses Blocks die Abfrage bei Ollama.
        speichern = laufumgebung.speichere_umgebung
        with patch.object(ollama_aufruf, "lies_modellangaben", return_value=modellangaben):
            assert lies_abbruch(speichern, plan, "qwen3.5") == ""
        aktualisiert = {"digest": "neu", "size": 1, "size_vram": 1}
        with patch.object(ollama_aufruf, "lies_modellangaben", return_value=aktualisiert):
            assert "aktualisiert" in lies_abbruch(speichern, plan, "qwen3.5")


def pruefe_messdateien():
    """Wertet denselben Testlauf mit zwei, einer und schließlich keiner Messung aus."""
    plan = replace(
        versuchsplan.funktionstest,
        name="sonderfall",
        modelle=["testmodell"],
        belege=[1],
        varianten=["G", "I"],
    )
    # TemporaryDirectory entfernt am Ende alle Testdateien. StringIO sammelt die Meldungen,
    # damit erwartete Fehler aus dem Test nicht wie Probleme in echten Läufen aussehen.
    with (
        TemporaryDirectory() as testordner,
        patch.object(dateien, "LAEUFE", Path(testordner)),
        redirect_stdout(StringIO()) as meldungen,
    ):
        # 1. Einen Lauf mit einer leeren Modellausgabe und einem technischen Fehler anlegen
        auswahl = {"batch": plan.batch, "belege": ["SYN-01"]}
        dateien.speichere_json(dateien.bestimme_auswahldatei(plan), auswahl)
        leere_ausgabe = erstelle_testmessung("{}")
        speichere_testmessung(plan, leere_ausgabe)
        technischer_fehler = erstelle_testmessung(None)
        technischer_fehler.variante = "I"
        technischer_fehler.fehler = "Timeout"
        speichere_testmessung(plan, technischer_fehler)

        # 2. Beide zählen als Messung und bekommen ein Diagramm.
        berichtsordner = Path(testordner) / "berichte"
        ablauf.werte_messungen_aus(plan, berichtsordner)
        assert "Ausgewertete Messungen: 2 von 2." in meldungen.getvalue()
        assert (berichtsordner / "felder_G.png").is_file()
        assert (berichtsordner / "felder_I.png").is_file()

        # 3. Die Messdatei von I ist jetzt beschädigt. Nur ihr Diagramm muss verschwinden.
        eigenes_bild = berichtsordner / "felder_notizen.png"
        eigenes_bild.write_bytes(b"Notizen")
        datei_i = dateien.bestimme_messdatei(
            plan=plan, modell="testmodell", beleg="SYN-01", variante="I"
        )
        datei_i.write_text("{", encoding="utf-8")
        ablauf.werte_messungen_aus(plan, berichtsordner)
        assert str(datei_i) in meldungen.getvalue()
        assert not (berichtsordner / "felder_I.png").exists()
        assert (berichtsordner / "felder_G.png").is_file()
        assert (berichtsordner / "auswertung.xlsx").is_file()
        assert (berichtsordner / "rangliste.png").is_file()

        # 4. Ohne lesbare Messungen bleibt nur das eigene Bild im Berichtsordner.
        # Eine leere Liste ist zwar gültiges JSON, aber keine Messung.
        datei_g = dateien.bestimme_messdatei(
            plan=plan, modell="testmodell", beleg="SYN-01", variante="G"
        )
        datei_g.write_text("[]", encoding="utf-8")
        ablauf.werte_messungen_aus(plan, berichtsordner)
        assert not (berichtsordner / "felder_G.png").exists()
        assert not (berichtsordner / "auswertung.xlsx").exists()
        assert not (berichtsordner / "rangliste.png").exists()
        assert eigenes_bild.read_bytes() == b"Notizen"
        assert datei_i.read_text(encoding="utf-8") == "{"


pruefe_betraege()
pruefe_schreibweisen()
pruefe_antworten()
pruefe_exakte_treffer()
pruefe_leistungswerte()
pruefe_messzeiten()
pruefe_gpu_werte()
pruefe_belegauswahl()
pruefe_versuchsbedingungen()
pruefe_messdateien()
print("Alle Prüfungen der Sonderfälle bestanden.")
