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
| [einrichten.sh](einrichten.sh) | Legt nach dem Herunterladen `.venv` an, installiert die Pakete und startet `pruefe_archiv.py`, falls das Archiv da ist | |
| [.gitattributes](.gitattributes) | Sorgt dafür, dass `einrichten.sh` auch unter Windows lauffähig ausgecheckt wird | |
| [versuchsplan.py](versuchsplan.py) | Legt fest, was getestet wird | |
| [dateien.py](dateien.py) | Kennt alle Ordner, liest und schreibt JSON | |
| [pruefe_archiv.py](pruefe_archiv.py) | Vergleicht die Urteile mit dem Archiv und startet die Prüfung der Sonderfälle | `pandas` |
| [sonderfaelle.py](sonderfaelle.py) | Prüft Schreibweisen, Feldurteile, beschädigte Messdateien und Berichte in einem Testordner | `tempfile`, `contextlib` |
| **[messen/ablauf.py](messen/ablauf.py)** | **Schritt 1**: befragt die Modelle und speichert jede Messung | |
| [messen/pdf_bilder.py](messen/pdf_bilder.py) | Wandelt einen Beleg in Bilder um | `pymupdf` |
| [messen/anfragebau.py](messen/anfragebau.py) | Setzt Prompt, Schema und Modelleinstellungen zusammen | |
| [messen/ollama_aufruf.py](messen/ollama_aufruf.py) | Schickt die Anfrage an Ollama | `ollama`, `httpx` |
| **[auswerten/ablauf.py](auswerten/ablauf.py)** | **Schritt 2**: vergleicht die Messungen mit den Referenzwerten | `pandas` |
| [auswerten/laden.py](auswerten/laden.py) | Lädt Messungen und Referenzwerte | |
| [auswerten/normalisierung.py](auswerten/normalisierung.py) | Gleicht Schreibweisen an | `datetime`, `decimal`, `re`, `unicodedata` |
| [auswerten/bewertung.py](auswerten/bewertung.py) | Liest die Modellantwort und beurteilt jedes Feld | `json`, `decimal`, `functools` |
| [auswerten/zaehlung.py](auswerten/zaehlung.py) | Zählt Treffer und sortiert vollständige Läufe | `pandas` |
| [auswerten/bericht.py](auswerten/bericht.py) | Schreibt Excel-Datei und Diagramme und entfernt veraltete Berichte des Plans | `pandas`, `seaborn`, `matplotlib`, `xlsxwriter` |

`messen` und `auswerten` benutzen sich nicht gegenseitig. Verbunden sind sie nur über die Messdateien.

## Was in einer Messdatei steht

Der Pfad nennt Lauf, Variante, Modell und Beleg: `laeufe/vergleich01/G/qwen3.5/SYN-04.json`

| Eintrag | Inhalt |
|---|---|
| `anfrage` | Modell, Nachrichten ohne Bilder, Optionen, Ausgabeformat und Einstellung für das Denken |
| `antwort` | Der Text des Modells, nach einem technischen Fehler `null` |
| `stoppgrund` | Ollama meldet `stop` bei regulärem Ende und `length` am Tokenlimit. Fehlt die Angabe, bleibt sie unbekannt. |
| `fehler` | Die Fehlermeldung, sonst `null` |
| `sekunden` | Die Dauer laut Ollama, nach einem technischen Fehler `null` |

Die Messdatei enthält entweder einen Antworttext oder eine Fehlermeldung. Ein leeres Objekt `{}` belegt keinen Modellaufruf. Die Auswertung überspringt solche Dateien und nennt ihren Pfad.

Mit `{"antwort": "{}"}` ist dagegen ein Aufruf belegt. Das Modell hat keinen der acht Schlüssel geliefert. Alle acht Felder zählen als technisch fehlend.

Frühere Laborläufe enthalten keinen Stoppgrund. Das Archiv nennt ihn `done_reason`. Bei einem Tokenabbruch bleibt der Text in der Messdatei erhalten. Die Auswertung zählt alle acht Felder als technisch fehlend.

Bei neuen Läufen stammt die Dauer von Ollama. Im alten Archiv maß das aufrufende Programm die Zeit. Beim Vergleich von Laufzeiten ist dieser Unterschied wichtig.

Die Referenzwerte kommen beim Messen nicht vor. Sie werden erst beim Auswerten gelesen.
