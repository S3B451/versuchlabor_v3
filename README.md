# Versuchslabor für Rechnungsdaten, Fassung 3

Fünf lokale Modelle lesen Rechnungen aus. Das Labor zeigt, welcher Prompt mit welchem Schema am besten funktioniert.

## Einmalig: Labor einrichten

Gebraucht werden Python 3.11 und der Ordner `../../rechnungen_synthetisch`. Er liegt außerhalb des Labors und wird nicht mit heruntergeladen.

1. Im Ordner des Labors Git Bash öffnen und das Skript starten. Es legt die virtuelle Umgebung `.venv` an, installiert die Pakete und prüft die Auswertung.

   ```bash
   bash einrichten.sh
   ```

2. In jedem neuen PowerShell-Fenster die Umgebung aktivieren:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

3. Zum Messen Ollama installieren und die Modelle laden. Ihre Namen stehen in [katalog/modelle.json](katalog/modelle.json) jeweils unter `model`.

## Versuch durchführen

1. In [versuchsplan.py](versuchsplan.py) oben in `waehle_plan` den gewünschten Plan eintragen.
2. Ollama starten.
3. Das Labor starten. Es befragt erst die Modelle und wertet dann die Messungen aus.

   ```powershell
   python main.py
   ```

Im Ordner `ergebnisse/<Name des Plans>` liegen die Diagramme und `auswertung.xlsx` mit Rangliste, Fehlern, allen Werten und zwei Zeitblättern.

**Nur auswerten.** In [main.py](main.py) die Zeile `messen.ablauf.messe_modelle(plan)` auskommentieren. Dafür genügen die gespeicherten Messungen, die Belegliste und die Referenzwerte. Die PDFs werden nicht geöffnet.

## Neuen Plan anlegen

In `versuchsplan.py` einen vorhandenen Plan kopieren, umbenennen und anpassen. Der Eintrag `name` bestimmt den Ordner.

- `"G"` nimmt Prompt und Schema aus `katalog/varianten/G`.
- `"F_mit_B"` nimmt den Prompt aus F und das Schema aus B.
- Modelle und Varianten kannst du später im selben Plan ergänzen oder weglassen. Das Labor misst nur, was noch fehlt. Für einen neuen Prompt oder ein neues Schema legst du deshalb am besten einen neuen Variantenordner an.
- Wer Auflösung, Zeitlimit, eine Modelleinstellung oder den Text einer vorhandenen Variante ändert, gibt dem Plan einen neuen Namen. Vergisst du das, stoppt das Labor beim Neustart und nennt die Abweichung. Gibt es noch keine Messungen, kannst du stattdessen den Ordner `laeufe/<Plan>` löschen. Neu geladene Modelle und Updates von Ollama oder dem Grafiktreiber bemerkt es nicht. Führe deshalb während eines Laufs kein `ollama pull` aus.
- Jedes Modell und jede Variante steht im Plan nur einmal. Für Wiederholungen bekommt jeder Durchgang einen eigenen Plannamen.

## Belege auswählen

Für einen eigenen Batch legst du die PDFs und ihre Referenzwerte in zwei Ordner. Jedes Paar hat denselben Dateinamen bis auf die Endung.

```text
eingaben/hauptuntersuchung/
    belege/
        Rechnung 01.pdf
        Rechnung 02.pdf
    referenzen/
        Rechnung 01.json
        Rechnung 02.json
```

Im Versuchsplan legst du mit zwei Einträgen fest, welche Belege das Labor verarbeitet.

| Auswahl | `batch` | `belege` |
|---|---|---|
| Alle PDFs in alphabetischer Reihenfolge | `"hauptuntersuchung"` | `None` |
| Eigene Reihenfolge, Dateinamen ohne Endung | `"hauptuntersuchung"` | `["Rechnung 02", "Rechnung 01"]` |
| Synthetische Belege nach Nummer | `"synthetisch"` | `[4, 11, 20]` |

Vor der ersten Modellanfrage öffnet das Labor jede PDF einmal. Es meldet doppelte Einträge bei Modellen, Varianten und Belegen, fehlende Dateien und PDFs, die beschädigt oder mit einem Passwort geschützt sind. Sobald die Prüfung bestanden ist, speichert es Batch und Reihenfolge in `laeufe/<Plan>/belege.json`. Beim Neustart und Auswerten gilt diese Liste. **Gib dem Plan einen neuen Namen, wenn du den Batch oder die Auswahl änderst.** Nennt der Plan andere Belege als die gespeicherte Auswahl, stoppt das Labor mit einem Hinweis. Später hinzugefügte PDFs bleiben bei `belege=None` ohne Hinweis außen vor. Die Startmeldung zeigt, wie viele Belege ausgewählt sind.

## Messablauf und Zeiten

Das Labor liest Prompts, Schemas und Modelleinstellungen einmal beim Start. Änderungen am Katalog wirken erst beim nächsten Start.

Es geht für jedes Modell eine Variante nach der anderen durch. Vor der ersten offenen Messung je Modell lädt es das Modell mit der synthetischen Rechnung SYN-19. Ist SYN-19 selbst zuerst an der Reihe, verwendet es SYN-01. Ein bereits vollständiger Lauf braucht keinen Aufwärmaufruf.

Der Aufwärmaufruf zählt für die Auswertung nicht mit. Schlägt er fehl, zeigt das Labor eine Meldung und misst weiter. Die erste Messung kann dann länger dauern. Beim Fortsetzen wärmt es nur Modelle mit offenen Messungen erneut auf.

In jeder neuen Messdatei steht unter `leistung`, wie lange der Weg vom Öffnen der PDF bis zur Antwort dauerte. Die JSON-Prüfung folgt erst in der Auswertung. `umgebung.json` im Laufordner enthält Auflösung, Zeitlimit, Ollama-Version und die Anfragen mit Prompt, Schema und Modelleinstellungen. Grafikkarte und Treiber stehen in [katalog/messrechner.json](katalog/messrechner.json). Das Labor liest diese Datei nicht. Trage dort nach einem Treiberupdate den neuen Stand ein, `nvidia-smi` zeigt beides an. Den Speicherbedarf eines Modells zeigt `ollama ps`, solange es geladen ist. Dort steht auch, ob es ganz auf die Grafikkarte passt. Die [Systematik](SYSTEMATIK.md) erklärt die einzelnen Werte.

### Zeiten in Excel lesen

- **Messzeiten** zeigt jeden gespeicherten Modellaufruf einmal. Filtere nach `regulaer`, um die Aufrufe für die Zeitkennzahlen zu sehen. Ollama kann Teile der vorigen Anfrage wiederverwenden und dadurch schneller antworten. Das Labor erfasst nicht, bei welchen Aufrufen das der Fall war.
- **Zeitübersicht** fasst die Aufrufe je Modell und Variante zusammen. Wähle in `seitenklasse` entweder `Gesamt` oder die gewünschte Seitenzahl. Spalten mit `bis_antwort` messen vom Öffnen der PDF bis zur Antwort, Spalten mit `inferenz` nur die Rechenzeit von Ollama ohne Laden. Die Spalte `sekunden_median` in der Rangliste enthält dagegen die Gesamtdauer laut Ollama und berücksichtigt alle Aufrufe mit einer Dauer.

Ein technischer Fehler, ein Abbruch am Tokenlimit oder unbrauchbares JSON zählt als Fehlschlag. Fehlschläge und Aufrufe mit mehr als einem Verbindungsversuch gehen nicht in die Zeitkennzahlen ein. Eine Antwort kann fachlich falsch sein und trotzdem eine reguläre Zeit liefern.

## Gut zu wissen

- Ein Neustart überspringt jede vorhandene Messdatei, auch einen gespeicherten Fehler. Während des Schreibens endet der Dateiname auf `.json.tmp`. Nach einem Abbruch genügt ein Neustart, um diese Messung zu wiederholen.
- Fehlen noch Messungen, ist die Rangliste vorläufig. `gemessen` und `geplant` zeigen den Umfang je Variante. Vergleiche Quoten erst, wenn beide Zahlen überall gleich sind, denn eine Variante mit wenigen leichten Belegen kann sonst vorne stehen. Varianten ohne Messung fehlen in der Liste.
- Beim erneuten Auswerten überschreibt das Labor den alten Bericht. Hast du alle Messungen einer Variante gelöscht, bleibt ihr altes Diagramm `felder_<Variante>.png` liegen.
- `messungen_komplett` zählt Modellaufrufe mit acht richtigen Feldern. Ein Beleg kann bei fünf Modellen bis zu fünfmal zählen.
- Ist Ollama nicht erreichbar, wartet das Programm und versucht es erneut. Die Wartezeit steht in [messen/ollama_aufruf.py](messen/ollama_aufruf.py).
- Meldet Ollama einen Fehler oder läuft das Zeitlimit ab, wird das gespeichert. Alle acht Felder zählen dann als „Technisch fehlend“. Zum Wiederholen die Messdatei unter `laeufe` löschen.
- Am Tokenlimit bleibt die Teilantwort zur Fehlersuche erhalten. Sie erhält keine Treffer. Bei technischen Fehlern, ungültigem JSON oder fehlenden Feldern erklärt die Spalte `ursache` den Grund.

## Ein Modell ergänzen

Für ein Modell mit bekanntem Nachrichtenformat genügt ein Eintrag in [katalog/modelle.json](katalog/modelle.json). Kopiere einen passenden Eintrag und passe Modellname und Optionen an. Verwende den neuen Katalognamen im Versuchsplan.

| `nachrichtenformat` | So erhält das Modell die Aufgabe |
|---|---|
| `standard` | Systemtext und Auftrag mit eingebettetem Schema |
| `nuextract` | Vorlage und Anweisung als eigene Nachrichten. Nur dieses Format braucht `template.json` aus dem Ordner des Schemas. |

Unabhängig davon legt `format` fest, was Ollama bei der Antwort erzwingt. `schema` gibt das vollständige Schema vor, `json` verlangt gültiges JSON.

## Prüfen, ob die Auswertung noch stimmt

```powershell
python -m pytest
```

Das startet alle Tests im Ordner `tests`. Sie prüfen an ausgewählten Fällen Schreibweisen, Feldurteile, Zeiten, den Stopp bei geänderten Bedingungen und eine kleine Auswertung mit Bericht. Am Ende steht, wie viele Tests bestanden sind. Schlägt einer fehl, zeigt pytest die betroffene Zeile mit den verglichenen Werten.

Einen einzelnen Test startest du mit seinem Namen, zum Beispiel `python -m pytest -k test_betraege`.

Die Tests laufen ohne Ollama. Ihre Dateien legen sie außerhalb des Labors in einem temporären Ordner an. Deine Messungen und Berichte bleiben unverändert.

## Was als richtig zählt

Verschiedene Schreibweisen sind erlaubt, zum Beispiel `1.234,50 €` und `1234.50` oder `08.07.26` und `08.07.2026`. Die Regeln stehen in [auswerten/normalisierung.py](auswerten/normalisierung.py). Die Spalte `exakt` zählt nur Werte, die ohne diese Hilfe gleich sind.

**Beträge.** Die Anführungszeichen in der Modellantwort entscheiden, wie das Labor einen Punkt liest.

| Wert in der JSON-Antwort | Wert für den Vergleich | Grund |
|---|---|---|
| `"18.445"` | `18445.00` | Im Text trennt der Punkt eine Tausendergruppe ab. |
| `18.445` | `18.445` | In einer JSON-Zahl ist der Punkt immer das Dezimalzeichen. |
| `"1.234,50 €"` | `1234.50` | Der Punkt trennt die Tausender, das Komma die Cent. |
| `"€ -491,05"` | `-491.05` | Das Minus gilt auch hinter dem Eurozeichen. |
| `"132,69 + 19 %"` | `132,69 + 19 %` | Der Zusatz bleibt Teil des Textes. |

Der gesamte Betrag muss stimmen. Das Labor ergänzt fehlende Nullen und rundet nie. Deshalb zählt `132.6901` bei einem Referenzwert von `132.69` als falsch.

Bei Namen gelten etwa `Groß` und `GROSS` als gleich. Bei IBANs zählen alle Konten einschließlich mehrfach gelieferter Einträge. Reihenfolge, Leerzeichen und Zeilenumbrüche spielen beim Vergleich keine Rolle.

Datumsangaben brauchen Tag, Monat und Jahr. Beispiele sind `8. Juli 2026`, `08.07.26` und `2026-07-08`. Zweistellige Jahre bedeuten in diesem Versuch 20JJ. Angaben wie `heute` bleiben unverändert.

## Benötigte Ordner

Das Labor liest `../../rechnungen_synthetisch` (Belege und Referenzwerte) und ändert dort nichts. Der Ordner `versuchslabor` wird zum Ausführen nicht gebraucht.

Der Bericht der ersten Versuchsreihe mit 900 Messungen liegt nur lokal in `ergebnisse/archiv900`. Das Labor kann ihn nicht mehr neu erstellen.

Weitere Unterlagen: [Aufbau](SYSTEMATIK.md) · [Python-Leitfaden](../versuchslabor/python_coding_leitfaden_f_r_prototypen.md) · [Versuchsplan der ersten Reihe](../optimierung/Protokoll.md) · [Sonderfälle](../optimierung/fehler/Sonderfaelle.md)
