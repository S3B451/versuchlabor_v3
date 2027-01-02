# Wie das Versuchslabor funktioniert

Dieser Rundgang folgt einem Beleg vom Versuchsplan bis zum Bericht. Als Beispiel eignet sich der Plan `funktionstest` mit Modell `qwen3.5`, Variante `G` und Beleg `SYN-01`. Welcher Plan tatsächlich aktiv ist, steht in `waehle_plan()`.

## So führst du durch den Code

- Erkläre auf Deutsch. Dein Gegenüber kann programmieren und lernt Python. Frage bei Bedarf nach einer vertrauten Sprache für Vergleiche.
- Lies vor jedem Schritt die genannten Stellen und prüfe „Gilt, solange“. Bei Abweichungen gilt der Code. Weise auf die Abweichung hin.
- Behandle pro Antwort einen nummerierten Schritt oder Teilschritt. Zeige die entscheidenden Zeilen und erkläre, was hineingeht, was geschieht und was weitergegeben wird.
- Trenne Erklärung und Bewertung. Lass dein Gegenüber zuerst selbst beurteilen, was es behalten würde. Besprecht bei Bedarf den Zweck, die Folgen eines Wegfalls und den [Leitfaden V2](../versuchslabor/python_coding_leitfaden_f_r_prototypen_v2.md).
- Frage, was offen ist, und warte. Nenne beim Pausieren die nächste Stelle. Kehre nach Zwischenfragen dorthin zurück. Überspringe auf Wunsch einzelne Schritte.
- Erkläre Fachwörter beim ersten Auftreten. Nutze die Begriffe aus [AGENTS.md](AGENTS.md). Keine Prüfungsfragen.
- Lies beim Rundgang nur. Starte keine Messung und ändere den Code erst auf ausdrücklichen Wunsch. Fasse zum Schluss den Weg vom Plan bis zum Bericht und offene Entscheidungen zusammen.

## 1. Was macht das Labor?

Das Labor vergleicht, wie gut lokale Bildmodelle mit unterschiedlichen Prompts und Schemata acht Rechnungsfelder auslesen. Ein Prompt ist der Auftrag an das Modell. Das Schema beschreibt die erwartete Antwort.

- **1.1 Einstieg** Lies die Übersicht in [SYSTEMATIK.md](SYSTEMATIK.md) und dann [main.py](main.py). Nach der Planauswahl startet `messe_modelle` die Messung. `werte_messungen_aus` erstellt anschließend den Bericht. Schon ein Import von `main.py` startet den Ablauf.
- **1.2 Ordner** Folge den Pfaden in [dateien.py](dateien.py). `katalog` enthält die Vorgaben, `laeufe` die Messungen und `ergebnisse` die Berichte. Eigene Belege und Referenzwerte liegen getrennt unter `eingaben/<Batch>/`. Beim Batch `synthetisch` liest das Labor beide aus `../../rechnungen_synthetisch`.
- **Python** Der Operator `/` verbindet bei `Path` die Teile eines Dateipfads.
- **Gilt, solange** Messung und Auswertung ihre Daten über Dateien austauschen.

## 2. Welche Belege gehören zum Versuch?

- **2.1 Plan** Lies in [versuchsplan.py](versuchsplan.py) zuerst `waehle_plan`, dann `Versuchsplan` und `funktionstest`. Der Name bestimmt die Unterordner in `laeufe` und `ergebnisse`.
- **2.2 Auswahl** Folge in [belegauswahl.py](belegauswahl.py) der Funktion `lege_belege_fest`. Beim ersten Start sucht `suche_belege` für `belege=None` alle PDFs. Bei einer Liste übernimmt `bestimme_belegnamen` die Namen oder macht aus der synthetischen Nummer 1 die ID `SYN-01`.
- **2.3 Prüfung** `pruefe_eingaben` sucht doppelte Namen, öffnet die PDFs zur Probe und prüft, ob die Referenzdateien existieren. Ihre Werte bleiben ungelesen. Erst danach wird die Auswahl in `belege.json` gespeichert.
- **2.4 Neustart** `lade_auswahl` übernimmt die gespeicherte Reihenfolge. Neu hinzugekommene PDFs bleiben außen vor. Ein anderer Batch oder eine abweichende ausdrückliche Belegliste stoppt den Lauf.
- **Python** `@dataclass` bündelt die Angaben eines Plans. `None` und eine leere Liste haben bei der Auswahl unterschiedliche Folgen.
- **Gilt, solange** Messung und Auswertung dieselbe gespeicherte Belegliste verwenden.

## 3. Wie entsteht eine Messung?

Beginne in [messen/ablauf.py](messen/ablauf.py) bei `messe_modelle`. Kehre nach jedem Funktionsaufruf zur aufrufenden Stelle zurück.

- **3.1 Anfragen vorbereiten** In [messen/anfragebau.py](messen/anfragebau.py) bauen `erstelle_anfragen` und `erstelle_anfrage` für jede Kombination aus Modell und Variante eine Anfrage ohne Bilder. Bei `F_mit_B` stammen Systemtext und Prompt aus F, Schema und gegebenenfalls Vorlage aus B.
- **3.2 Modellunterschiede** Vergleiche in [katalog/modelle.json](katalog/modelle.json) die Angaben `nachrichtenformat` und `format`. Erstere steuert den Aufbau der Nachrichten, Letztere die Ausgabevorgabe für Ollama. NuExtract erhält zusätzlich eine Vorlage aus `template.json`. Granite erhält das Schema im Auftrag und als Ausgabevorgabe nur `json`.
- **3.3 Reihenfolge** `messe_modelle` erstellt einen Ollama-Client für den Lauf. `messe_offene_belege` geht je Modell die Varianten und darin die Belege durch. Jede vorhandene Messdatei wird übersprungen, auch ein gespeicherter Fehler. Ob sich Prompt, Schema oder Auflösung seitdem geändert haben, prüft das Labor nicht.
- **3.4 Aufwärmen** `waerme_modell_auf` nutzt vor dem ersten offenen Beleg je Modell eine andere synthetische Rechnung. Die Aufwärmantwort wird verworfen. Schlägt das Aufwärmen fehl, erscheint nur eine Meldung und die Messung geht weiter.
- **3.5 Zeit messen** `messe_beleg` startet die Uhr vor der PDF-Umwandlung. `wandle_beleg_um` in [messen/pdf_bilder.py](messen/pdf_bilder.py) liefert ein PNG je Seite. Die Uhr stoppt nach dem Modellaufruf. Die JSON-Prüfung folgt erst in der Auswertung.
- **3.6 Modell befragen** In [messen/ollama_aufruf.py](messen/ollama_aufruf.py) ergänzt `befrage_modell` die Bilder in einer Kopie der Nachrichten. Bei einem Zeitlimit oder einer Fehlermeldung von Ollama entsteht eine Fehlermessung. Bei einem Verbindungsabbruch stoppt der Lauf. Der offene Beleg kommt beim Neustart erneut an die Reihe.
- **Python** `with` schließt den Client beim Verlassen des Blocks. `try` und `except` behandeln ausgewählte Fehler.
- **Gilt, solange** die Anfragen vor den Belegen entstehen und alle Modelle denselben Client nutzen.

## 4. Was steht in der Messdatei?

- **4.1 Inhalt** Vergleiche `Messung` in [messen/ollama_aufruf.py](messen/ollama_aufruf.py) und `Leistung` in [messwerte.py](messwerte.py). Die Datei enthält die Anfrage ohne Bilder, Antwort oder Fehler, Stoppgrund und Leistungswerte. Bei einem Abbruch am Tokenlimit bleibt die Teilantwort erhalten.
- **4.2 Speichern** Folge in [dateien.py](dateien.py) den Funktionen `bestimme_messdatei` und `speichere_json`. Das Beispiel landet unter `laeufe/funktionstest/G/qwen3.5/SYN-01.json`. Erst die fertig geschriebene Datei erhält diesen Namen.
- **Python** `asdict` wandelt die Messung samt Leistungswerten in verschachtelte Dictionaries um. `str | None` steht für Text oder einen fehlenden Wert.
- **Gilt, solange** jede abgeschlossene Messung eine eigene Datei erhält.

## 5. Wie entsteht der Bericht?

Beginne in [auswerten/ablauf.py](auswerten/ablauf.py) bei `werte_messungen_aus`. Verfolge am Beispiel, wie aus einer Messung acht Feldvergleiche und eine Zeitzeile werden.

- **5.1 Laden** `lade_belege` in [belegauswahl.py](belegauswahl.py) liest die Auswahl ohne PDFs. In [auswerten/laden.py](auswerten/laden.py) lädt `lade_messungen` die vorhandenen Dateien. Vergleiche `GespeicherteMessung` mit `Messung` aus Schritt 4.1. Fehlen alle Messungen, entfällt der Bericht.
- **5.2 Antwort prüfen** In [auswerten/bewertung.py](auswerten/bewertung.py) prüft `pruefe_messung` zuerst, ob ein technischer Fehler gespeichert ist. `lies_antwort` erwartet ein JSON-Objekt mit genau den acht Schlüsseln. Fehlende, zusätzliche oder doppelte Schlüssel sowie unzulässige Zahlen wie `NaN` führen zu null Treffern. Ein Schlüssel mit `null` ist vorhanden.
- **5.3 Felder beurteilen** `vergleiche_felder` lädt die Referenzwerte und ruft `beurteile_feld` auf. [auswerten/normalisierung.py](auswerten/normalisierung.py) gleicht Schreibweisen an. Bei der Referenz `08.07.2026` ist `08.07.26` richtig, aber nicht exakt.
- **5.4 Zeitzeile bilden** `erstelle_messzeit` in [auswerten/zeiten.py](auswerten/zeiten.py) nutzt dieselbe Antwortprüfung. Fehlschläge und frühere Messungen mit mehreren Verbindungsversuchen schließen eine Zeit aus den regulären Kennzahlen aus.
- **5.5 Qualität zusammenfassen** `erstelle_rangliste` in [auswerten/zaehlung.py](auswerten/zaehlung.py) fasst alle Modelle je Variante zusammen. Die Quote zählt richtige Felder unter allen bewerteten Feldern. `messungen_komplett` zählt Aufrufe mit acht Treffern.
- **5.6 Zeiten zusammenfassen** `erstelle_uebersicht` gruppiert nach Modell und Variante, jeweils insgesamt und nach Seitenklasse. Median und Mittelwert berücksichtigen nur reguläre Zeiten. Der separate `sekunden_median` der Rangliste nutzt alle vorhandenen Ollama-Gesamtdauern je Variante.
- **5.7 Export und Diagramme** In [auswerten/bericht.py](auswerten/bericht.py) filtert `schreibe_excel` die Fehler und schreibt fünf Tabellenblätter. `zeichne_rangliste` verwendet die fertigen Quoten. `zeichne_felder` zählt selbst Belege je Modell und Treffer je Modell und Feld für eine Variante.
- **Python** `groupby` bildet Gruppen. Erst eine Berechnung wie `sum` fasst die Werte jeder Gruppe zusammen. `pivot_table` ordnet die Treffer nach Modell und Feld an und summiert sie hier zugleich.
- **Aussagekraft** Wurden die Prompts an denselben Belegen entwickelt, zeigen die Quoten vor allem, wie gut die Prompts für diese Belege funktionieren.
- **Gilt, solange** die Rangliste nach Variante und die Zeitübersicht zusätzlich nach Modell unterscheidet.

## 6. Welche Fälle sichern die Tests ab?

- **6.1 Beispiele** [tests/testhilfen.py](tests/testhilfen.py) liefert eine vollständige Antwort mit acht leeren Werten und eine Beispielmessung.
- **6.2 Bewertung** [tests/test_bewertung.py](tests/test_bewertung.py) prüft Schreibweisen, Schlüssel, ungültige Zahlen und den Unterschied zwischen richtig und exakt.
- **6.3 Messwerte** [tests/test_messwerte.py](tests/test_messwerte.py) prüft das Speichern und Laden sowie die Auswahl der Zeiten für die Kennzahlen.
- **6.4 Ablauf** [tests/test_ablauf.py](tests/test_ablauf.py) prüft den Verbindungsabbruch und die Erstellung der Berichtsdateien.
- **Python** `assert` prüft eine Bedingung. `Mock` spielt die Rolle von Ollama. `tmp_path` liefert einen temporären Ordner.
- **Gilt, solange** die Tests ohne laufenden Ollama-Server auskommen.

## 7. Wo gehören mögliche Änderungen hin?

Ordne die offenen Punkte aus dem Rundgang den Dateien zu. Nutze dafür die Abschnitte „Wo ändere ich was?“, „Prüfen“ und „Vorsicht“ in [AGENTS.md](AGENTS.md). Die Originalbelege und die Varianten A bis I gehören zur ersten Versuchsreihe und bleiben unverändert.

- **Gilt, solange** der Leitfaden V2 und die Projektregeln für dieses Labor gelten.
