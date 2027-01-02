# Aufbau

Gestartet wird `main.py`. Es liest den Versuchsplan und ruft nacheinander zwei Schritte auf.

Zum Kennenlernen gibt es [human_onboarding.md](human_onboarding.md). Sag einem Agenten: „Führe mich mit `human_onboarding.md` durch das Labor.“

```
versuchsplan.py  →  main.py  →  1. messen/ablauf.py     →  laeufe/<Name>      (Messungen als JSON)
                             →  2. auswerten/ablauf.py  →  ergebnisse/<Name>  (auswertung.xlsx)
```

| Datei | Aufgabe | Bibliothek |
|---|---|---|
| **[main.py](main.py)** | **Startpunkt**: erst messen, dann auswerten | |
| [einrichten.sh](einrichten.sh) | Legt nach dem Herunterladen `.venv` an, installiert die Pakete und startet die Tests | |
| [.gitattributes](.gitattributes) | Sorgt dafür, dass `einrichten.sh` auch unter Windows lauffähig ausgecheckt wird | |
| [AGENTS.md](AGENTS.md) | Regeln und Begriffe für Coding-Agents. [CLAUDE.md](CLAUDE.md) verweist darauf. | |
| [versuchsplan.py](versuchsplan.py) | Legt fest, was getestet wird | |
| [belegauswahl.py](belegauswahl.py) | Legt die Belege eines Laufs fest, prüft Plan und Eingabedateien und speichert die Auswahl | `pymupdf` |
| [dateien.py](dateien.py) | Kennt alle Ordner und Dateipfade und liest und schreibt JSON | |
| [messwerte.py](messwerte.py) | Beschreibt, was `messen` über einen Aufruf speichert und `auswerten` wieder liest | |
| **[messen/ablauf.py](messen/ablauf.py)** | **Schritt 1** erstellt einen Ollama-Client für den Lauf, wärmt Modelle auf, misst die Zeit bis zur Antwort und speichert jede Messung | `ollama` |
| [messen/pdf_bilder.py](messen/pdf_bilder.py) | Wandelt einen Beleg in Bilder um | `pymupdf` |
| [messen/anfragebau.py](messen/anfragebau.py) | Baut die Nachrichten nach `nachrichtenformat` aus dem [Modellkatalog](katalog/modelle.json) und setzt das Ausgabeformat nach `format` | |
| [messen/ollama_aufruf.py](messen/ollama_aufruf.py) | Schickt Anfragen und liest Zeiten und Tokens von Ollama | `ollama`, `httpx` |
| [katalog/messrechner.json](katalog/messrechner.json) | Hält Grafikkarte und Treiber des Messrechners fest. Reine Dokumentation, kein Code liest sie. | |
| **[auswerten/ablauf.py](auswerten/ablauf.py)** | **Schritt 2**: vergleicht die Messungen mit den Referenzwerten | `pandas` |
| [auswerten/laden.py](auswerten/laden.py) | Lädt Messungen und Referenzwerte | |
| [auswerten/normalisierung.py](auswerten/normalisierung.py) | Gleicht Schreibweisen an | `datetime`, `decimal`, `re`, `unicodedata` |
| [auswerten/bewertung.py](auswerten/bewertung.py) | Liest die Modellantwort und beurteilt jedes Feld | `json` |
| [auswerten/zaehlung.py](auswerten/zaehlung.py) | Zählt Treffer je Rechnung und fasst sie je Versuch, Modell und Variante zusammen | `pandas` |
| [auswerten/zeiten.py](auswerten/zeiten.py) | Erstellt Messzeiten und Zeitübersicht | `pandas` |
| [auswerten/bericht.py](auswerten/bericht.py) | Schreibt Einzelwerte und Übersichten nach Excel | `pandas`, `xlsxwriter` |
| [tests/test_bewertung.py](tests/test_bewertung.py) | Prüft Beträge, Schreibweisen, Feldurteile und exakte Treffer | |
| [tests/test_messwerte.py](tests/test_messwerte.py) | Prüft Leistungswerte und Zeitkennzahlen | `pytest` |
| [tests/test_ablauf.py](tests/test_ablauf.py) | Prüft Abbrüche beim Messen, die Trefferzahlen und die Berichtsdateien | `pytest` |
| [tests/testhilfen.py](tests/testhilfen.py) | Stellt den Tests eine Beispielmessung bereit | |
| [pytest.ini](pytest.ini) | Sorgt dafür, dass die Tests die Dateien im Hauptordner finden | `pytest` |

`messen` und `auswerten` benutzen sich nicht gegenseitig. Verbunden sind sie nur über die Messdateien.

## Welche Belege zum Lauf gehören

Beim Messen liefert `belegauswahl.lege_belege_fest` die Beleg-IDs in der Reihenfolge des Laufs, beim Auswerten `belegauswahl.lade_auswahl`. Eine ID ist der Dateiname ohne Endung. Beim ersten Messstart entsteht nach der Prüfung `laeufe/<Plan>/belege.json` mit `batch` und `belege`. Beim Fortsetzen und Auswerten gilt dieselbe Liste. Ohne diese Datei stoppt die Auswertung mit einem Hinweis.

Eigene Batches liegen in `eingaben/<Batch>/belege/` und `eingaben/<Batch>/referenzen/`. Im Batch `synthetisch` liegen PDF und JSON weiterhin zusammen in `../../rechnungen_synthetisch`. Beim Messen prüft das Labor nur, ob die Referenzdateien vorhanden sind.

## Was in einer Messdatei steht

Der Pfad nennt Lauf, Variante, Modell und Beleg: `laeufe/vergleich01/G/qwen3.5/SYN-04.json`

| Eintrag | Inhalt |
|---|---|
| `anfrage` | Modell, Nachrichten ohne Bilder, Optionen, Ausgabeformat und Einstellung für das Denken |
| `antwort` | Der Text des Modells, nach einem technischen Fehler `null` |
| `stoppgrund` | Ollama meldet `stop` bei regulärem Ende und `length` am Tokenlimit. Die Auswertung liest diese Angabe nicht. |
| `fehler` | Die Fehlermeldung, sonst `null` |
| `leistung` | Einzelwerte zum Aufruf |

Die Messdatei enthält entweder einen Antworttext oder eine Fehlermeldung.

`bewertung.lies_antwort` bricht das Einlesen der Antwort beim ersten doppelten Schlüssel (Schemafehler) oder bei `NaN`, `Infinity` und `-Infinity` ohne Anführungszeichen (ungültiges JSON) ab. Anschließend prüft die Funktion bei lesbaren Objekten, ob Schlüssel aus `FELDER` fehlen oder weitere hinzukommen. Beides zählt als Schemafehler. Die Reihenfolge ist beliebig und ein Schlüssel mit `null` gilt als vorhanden.

Bei einem Schemafehler oder ungültigem JSON gelten alle acht Felder als technisch fehlend. Die Spalte `ursache` nennt den Grund.

Die vier Spalten `versuch`, `modell`, `variante` und `beleg` entsprechen den Bestandteilen des Messdateipfads. `Alle Werte` enthält je Messung acht Zeilen. `zaehle_je_beleg` fasst diese acht Urteile zusammen. `Messzeiten` verbindet die Trefferzahlen und die Zeitwerte über die vier Spalten, sodass jede Messung genau einmal vorkommt.

Die `Qualitätsübersicht` summiert die Treffer je Versuch, Modell und Variante. Pro Kombination entspricht `geplant` der Anzahl ausgewählter Belege. Ein Fehlschlag erhöht `gemessen` um eins und `felder` um acht. Er trägt keine Treffer bei.

Die Referenzwerte kommen beim Messen nicht vor. Sie werden erst beim Auswerten gelesen.

## Einzelwerte unter `leistung`

Die Felder stehen in der Dataclass `Leistung` in `messwerte.py`. `messen` trägt sie ein, `auswerten` liest sie. Jede Messdatei enthält alle Einträge. Unbekannte Werte stehen auf `null`.

| Eintrag | Bedeutung |
|---|---|
| `seiten` | Anzahl der PDF-Seiten |
| `pdf_sekunden` | Dauer der Umwandlung aller Seiten in Bilder |
| `bis_antwort_sekunden` | Vom Öffnen der PDF bis zur Antwort oder zum Abbruch. Prompt, Schema und die Verbindung zu Ollama stehen dann schon bereit. Die spätere JSON-Prüfung ist ausgeschlossen. |
| `total_duration`, `load_duration`, `prompt_eval_duration`, `eval_duration` | Unveränderte Ollama-Zeiten in Nanosekunden für Gesamtdauer, Laden, Eingabe und Ausgabe |
| `prompt_eval_count`, `eval_count` | Eingabe- und Ausgabetokens |

Die eigenen Dauern stammen aus einer monotonen Uhr. Bei technischen Fehlern bleiben die selbst gemessenen Zeiten erhalten. Fehlende API-Werte stehen auf `null`.

## Zeitkennzahlen im Bericht

Die Feldvergleiche und die Zeitzeile verwenden dasselbe Ergebnis aus `bewertung.pruefe_messung`. Jeder Aufruf erscheint einmal in `Messzeiten`.

- `inferenz_sekunden` ergibt sich aus `(total_duration - load_duration) / 1_000_000_000`. Fehlt eine Angabe, bleibt die Inferenzzeit leer.
- `kontext_prozent` ist der Anteil der Eingabe- und Ausgabetokens am angeforderten Kontextfenster `anfrage.options.num_ctx`.
- `Zeitübersicht` zeigt je Versuch, Modell und Variante die Gesamtwerte und die vertretenen Seitenklassen (1, 2–3, 4–10 oder über 10). Für Median und Mittelwert zählen alle Aufrufe ohne Fehler in `pruefe_messung`.

## Angaben je Lauf

Auflösung und Zeitlimit stehen im Plan in `versuchsplan.py`. Die Anfrage ohne Bilder steht in jeder Messdatei unter `anfrage`. Grafikkarte und Treiber stehen von Hand eingetragen in [katalog/messrechner.json](katalog/messrechner.json).

Das Labor vergleicht diese Angaben beim Neustart nicht. Neue Modelle und Varianten dürfen im selben Plan dazukommen. Nach jeder anderen Änderung braucht der Plan einen neuen Namen.
