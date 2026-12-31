# Aufbau

Gestartet wird `main.py`. Es liest den Versuchsplan und ruft nacheinander zwei Schritte auf.

Zum Kennenlernen gibt es [human_onboarding.md](human_onboarding.md). Sag einem Agenten: „Führe mich mit `human_onboarding.md` durch das Labor.“

```
versuchsplan.py  →  main.py  →  1. messen/ablauf.py     →  laeufe/<Name>      (Messungen als JSON)
                             →  2. auswerten/ablauf.py  →  ergebnisse/<Name>  (Excel und Diagramme)
```

| Datei | Aufgabe | Bibliothek |
|---|---|---|
| **[main.py](main.py)** | **Startpunkt**: erst messen, dann auswerten | |
| [grafikspeicher.ps1](grafikspeicher.ps1) | Zeichnet im zweiten PowerShell-Fenster die Speicherbelegung von GPU 0 auf | `nvidia-smi` |
| [einrichten.sh](einrichten.sh) | Legt nach dem Herunterladen `.venv` an, installiert die Pakete und startet `pruefe_archiv.py`, falls das Archiv da ist | |
| [.gitattributes](.gitattributes) | Sorgt dafür, dass `einrichten.sh` auch unter Windows lauffähig ausgecheckt wird | |
| [versuchsplan.py](versuchsplan.py) | Legt fest, was getestet wird | |
| [belegauswahl.py](belegauswahl.py) | Legt die Belege eines Laufs fest, prüft Plan und Eingabedateien und speichert die Auswahl | `pymupdf` |
| [dateien.py](dateien.py) | Kennt alle Ordner und Dateipfade und liest und schreibt JSON | |
| [messwerte.py](messwerte.py) | Beschreibt, was `messen` über einen Aufruf speichert und `auswerten` wieder liest | |
| [pruefe_archiv.py](pruefe_archiv.py) | Vergleicht die Urteile mit dem Archiv und startet die Prüfung der Sonderfälle | `pandas` |
| [sonderfaelle.py](sonderfaelle.py) | Prüft Schreibweisen, Feldurteile, beschädigte Messdateien und Berichte in einem Testordner | `tempfile`, `contextlib` |
| **[messen/ablauf.py](messen/ablauf.py)** | **Schritt 1**: wärmt Modelle auf, misst die Zeit bis zur Antwort und speichert jede Messung | |
| [messen/laufumgebung.py](messen/laufumgebung.py) | Speichert Auflösung, Zeitlimit, Ollama-Version, Grafikkarte und Modellangaben und stoppt einen Neustart unter anderen Bedingungen | `nvidia-smi` |
| [messen/pdf_bilder.py](messen/pdf_bilder.py) | Wandelt einen Beleg in Bilder um | `pymupdf` |
| [messen/anfragebau.py](messen/anfragebau.py) | Baut die Nachrichten nach `nachrichtenformat` aus dem [Modellkatalog](katalog/modelle.json) und setzt das Ausgabeformat nach `format` | |
| [messen/ollama_aufruf.py](messen/ollama_aufruf.py) | Schickt Anfragen und liest Zeiten, Tokens und Modellangaben von Ollama | `ollama`, `httpx` |
| **[auswerten/ablauf.py](auswerten/ablauf.py)** | **Schritt 2**: vergleicht die Messungen mit den Referenzwerten | `pandas` |
| [auswerten/laden.py](auswerten/laden.py) | Lädt Messungen und Referenzwerte | |
| [auswerten/normalisierung.py](auswerten/normalisierung.py) | Gleicht Schreibweisen an | `datetime`, `decimal`, `re`, `unicodedata` |
| [auswerten/bewertung.py](auswerten/bewertung.py) | Liest die Modellantwort und beurteilt jedes Feld | `json`, `decimal`, `functools` |
| [auswerten/zaehlung.py](auswerten/zaehlung.py) | Zählt Treffer und sortiert vollständige Läufe | `pandas` |
| [auswerten/grafikspeicher.py](auswerten/grafikspeicher.py) | Lädt die Aufzeichnungen von `grafikspeicher.ps1` und ordnet sie den Aufrufen zu | `datetime`, `pandas` |
| [auswerten/zeiten.py](auswerten/zeiten.py) | Erstellt Messzeiten und Zeitübersicht | `pandas` |
| [auswerten/bericht.py](auswerten/bericht.py) | Schreibt Excel-Datei und Diagramme und entfernt frühere Berichte, zu denen keine Messungen mehr vorliegen | `pandas`, `seaborn`, `matplotlib`, `xlsxwriter` |

`messen` und `auswerten` benutzen sich nicht gegenseitig. Verbunden sind sie nur über die Messdateien.

## Welche Belege zum Lauf gehören

Beim Messen liefert `belegauswahl.lege_belege_fest` die Beleg-IDs in der Reihenfolge des Laufs, beim Auswerten `belegauswahl.lade_belege`. Eine ID ist der Dateiname ohne Endung. Beim ersten Messstart entsteht nach der Prüfung `laeufe/<Plan>/belege.json` mit `batch` und `belege`. Beim Fortsetzen und Auswerten gilt dieselbe Liste. Das Archiv und ältere Läufe ohne Auswahldatei verwenden die feste Auswahl aus dem Plan.

Eigene Batches liegen in `eingaben/<Batch>/belege/` und `eingaben/<Batch>/referenzen/`. Im Batch `synthetisch` liegen PDF und JSON weiterhin zusammen in `../../rechnungen_synthetisch`. Beim Messen prüft das Labor nur, ob die Referenzdateien vorhanden sind.

## Was in einer Messdatei steht

Der Pfad nennt Lauf, Variante, Modell und Beleg: `laeufe/vergleich01/G/qwen3.5/SYN-04.json`

| Eintrag | Inhalt |
|---|---|
| `anfrage` | Modell, Nachrichten ohne Bilder, Optionen, Ausgabeformat und Einstellung für das Denken |
| `antwort` | Der Text des Modells, nach einem technischen Fehler `null` |
| `stoppgrund` | Ollama meldet `stop` bei regulärem Ende und `length` am Tokenlimit. Fehlt die Angabe, bleibt sie unbekannt. |
| `fehler` | Die Fehlermeldung, sonst `null` |
| `sekunden` | Die Dauer laut Ollama, nach einem technischen Fehler `null` |
| `leistung` | Einzelwerte zum Aufruf. Im Archiv fehlt dieser Abschnitt. |

Die Messdatei enthält entweder einen Antworttext oder eine Fehlermeldung. Ein leeres Objekt `{}` belegt keinen Modellaufruf. Die Auswertung überspringt solche Dateien und nennt ihren Pfad.

Mit `{"antwort": "{}"}` ist dagegen ein Aufruf belegt. Das Modell hat keinen der acht Schlüssel geliefert. Alle acht Felder zählen als technisch fehlend.

Frühere Laborläufe enthalten keinen Stoppgrund. Das Archiv nennt ihn `done_reason`. Bei einem Tokenabbruch bleibt der Text in der Messdatei erhalten. Die Auswertung zählt alle acht Felder als technisch fehlend.

Bei neuen Läufen stammt die Dauer von Ollama. Im alten Archiv maß das aufrufende Programm die Zeit. Beim Vergleich von Laufzeiten ist dieser Unterschied wichtig.

Die Referenzwerte kommen beim Messen nicht vor. Sie werden erst beim Auswerten gelesen.

## Einzelwerte unter `leistung`

Die Felder stehen in der Dataclass `Leistung` in `messwerte.py`. `messen` trägt sie ein, `auswerten` liest sie. Für die Zeitblätter braucht eine Messung mindestens `beginn`, `ende`, `seiten`, `verbindungsversuche` und `bis_antwort_sekunden`. Alle anderen Werte dürfen fehlen.

| Eintrag | Bedeutung |
|---|---|
| `beginn`, `ende`, `seiten` | Lokale Zeitstempel mit Zeitzonenversatz und Anzahl der PDF-Seiten |
| `pdf_sekunden` | Dauer der Umwandlung aller Seiten in Bilder |
| `aufruf_sekunden` | Dauer des letzten Aufrufversuchs bei Ollama |
| `bis_antwort_sekunden` | Vom Öffnen der PDF bis zur Antwort oder zum Abbruch, einschließlich Verbindungsversuchen und Wartezeiten. Prompt und Schema sind dann schon geladen. Die spätere JSON-Prüfung ist ausgeschlossen. |
| `verbindungsversuche` | Anzahl der Aufrufversuche einschließlich des ersten |
| `aufwaermfehler` | Fehler beim Aufwärmen, nur bei der unmittelbar folgenden Messung. Sonst `null`. |
| `total_duration`, `load_duration`, `prompt_eval_duration`, `eval_duration` | Unveränderte Ollama-Zeiten in Nanosekunden für Gesamtdauer, Laden, Eingabe und Ausgabe |
| `prompt_eval_count`, `eval_count`, `prompt_eval_cached_count` | Eingabe-, Ausgabe- und wiederverwendete Tokens. Beim Cache bedeutet `0` keine Wiederverwendung und `null` unbekannt. |

Die eigenen Dauern stammen aus einer monotonen Uhr. Nur das bisherige Feld `sekunden` bleibt auf eine Nachkommastelle gerundet. Bei technischen Fehlern bleiben die selbst gemessenen Zeiten erhalten. Fehlende API-Werte stehen auf `null`.

## Zeitkennzahlen im Bericht

Die Feldvergleiche und die Zeitzeile verwenden dasselbe Ergebnis aus `bewertung.pruefe_messung`. Jeder Aufruf mit Leistungsdaten erscheint einmal in `Messzeiten`.

- `inferenz_sekunden` ergibt sich aus `(total_duration - load_duration) / 1_000_000_000`. Fehlt eine Angabe, bleibt die Inferenzzeit leer.
- `kontext_prozent` ist der Anteil der Eingabe- und Ausgabetokens am angeforderten Kontextfenster `anfrage.options.num_ctx`. Bereits wiederverwendete Tokens zählen zur Eingabe.
- `Zeitübersicht` zeigt je Modell und Variante die Gesamtwerte und die vertretenen Seitenklassen (1, 2–3, 4–10 oder über 10). Nur reguläre Aufrufe mit dem jeweiligen Zeitwert zählen für Median und Mittelwert. Cache-Zähler, GPU-Spitzen und Lücken beziehen sich auf alle Aufrufe. Die Gründe für einen Ausschluss können sich überschneiden.

## Angaben je Lauf

`laeufe/<Plan>/umgebung.json` enthält Auflösung, Zeitlimit, Ollama-Serverversion, GPU 0 und Treiberversion. Nach dem Aufwärmen ergänzt das Labor je Modell den Digest und die Angaben `size` und `size_vram` aus Ollamas Prozessliste in Byte. Die Werte beschreiben das geladene Modell. Die Spitzenbelegung der Karte wird hier nicht gemessen. Nicht verfügbare Angaben bleiben `null`.

Beim Neustart vergleicht das Labor die gespeicherte Auflösung und das Zeitlimit mit dem Plan. Prompt, Schema und Modelleinstellungen prüft es anhand der `anfrage` in den vorhandenen Messdateien. Den Digest vergleicht es, sobald das Modell geladen ist. Neue Modelle oder Varianten darf der Plan unter demselben Namen dazubekommen.

## Grafikspeicher der gesamten Karte

Die optionale Aufzeichnung schreibt je Start eine Datei `laeufe/<Plan>/gpu_yyyyMMdd_HHmmss_fff.csv` ohne Kopfzeile. Jede Zeile enthält die lokale Uhrzeit mit Datum und Millisekunden, den belegten Speicher und den Gesamtspeicher in MiB. Das angeforderte Intervall beträgt 100 ms. Die tatsächlichen Abstände ergeben sich aus den Zeitstempeln. Kurze Spitzen zwischen zwei Proben können fehlen.

Für die Zuordnung gelten `leistung.beginn` und `leistung.ende` in derselben Ortszeit. Die letzte Probe vor Beginn liefert die Grundlast, wenn sie höchstens 300 ms alt ist. Das entspricht drei angeforderten Intervallen. Die beobachtete Spitze ist der höchste Wert zwischen Beginn und Ende einschließlich beider Zeitpunkte. Beide Werte können gleich sein. Fehlt die jeweilige Probe, bleibt das Feld leer. `ohne_grundlast` und `ohne_spitze` zählen diese Lücken getrennt.
