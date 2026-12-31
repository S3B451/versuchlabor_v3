# Versuchslabor für Rechnungsdaten, Fassung 3

Fünf lokale Modelle lesen Rechnungen aus. Das Labor zeigt, welcher Prompt mit welchem Schema am besten funktioniert.

## Einmalig: Labor einrichten

Gebraucht werden Python 3.11 und der Ordner `../../rechnungen_synthetisch`. Er liegt außerhalb des Labors und wird nicht mit heruntergeladen.

1. Im Ordner des Labors Git Bash öffnen und das Skript starten. Es legt die virtuelle Umgebung `.venv` an, installiert die Pakete und prüft die Auswertung, falls das [Archiv](#benötigte-ordner) vorhanden ist.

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
3. Optional vor dem Lauf die [Aufzeichnung des Grafikspeichers](#grafikspeicher-aufzeichnen) starten.
4. Das Labor starten. Es befragt erst die Modelle und wertet dann die Messungen aus.

   ```powershell
   python main.py
   ```

Im Ordner `ergebnisse/<Name des Plans>` liegen die Diagramme und `auswertung.xlsx` mit Rangliste, Fehlern und allen Werten. Bei Läufen mit Leistungsdaten kommen zwei Zeitblätter hinzu.

**Archiv prüfen.** Für den Plan `archiv900` entfällt der Messschritt automatisch. Das Archiv bleibt auch dann unverändert, wenn eine Datei fehlt. Ollama wird dafür nicht gebraucht.

**Eigene Läufe nur auswerten.** In [main.py](main.py) die Zeile `messen.ablauf.messe_modelle(plan)` auskommentieren. Dafür genügen die gespeicherten Messungen, die Belegliste und die Referenzwerte. Die PDFs werden nicht geöffnet.

## Neuen Plan anlegen

In `versuchsplan.py` einen vorhandenen Plan kopieren, umbenennen und anpassen. Der Eintrag `name` bestimmt den Ordner.

- `"G"` nimmt Prompt und Schema aus `katalog/varianten/G`.
- `"F_mit_B"` nimmt den Prompt aus F und das Schema aus B.
- `messordner` bleibt `None`. Nur `archiv900` nennt dort einen eigenen Ordner.
- Wer Prompt, Schema, Auflösung, Zeitlimit oder eine Modelleinstellung ändert, gibt dem Plan einen neuen Namen. Vergisst du das, stoppt das Labor beim Neustart und nennt die Abweichung. Auch ein bei Ollama aktualisiertes Modell stoppt den Lauf. Ein Update von Ollama selbst oder des Grafiktreibers bemerkt das Labor nicht.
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

Vor der ersten Modellanfrage öffnet das Labor jede PDF einmal. Es meldet alle doppelten Modelle, Varianten und Belege, fehlende Dateien und PDFs, die beschädigt oder mit einem Passwort geschützt sind. Sobald die Prüfung bestanden ist, speichert es Batch und Reihenfolge in `laeufe/<Plan>/belege.json`. Beim Neustart und Auswerten gilt diese Liste. **Gib dem Plan einen neuen Namen, wenn du den Batch oder die Auswahl änderst.** Nennt der Plan andere Belege als die gespeicherte Auswahl, stoppt das Labor mit einem Hinweis. Später hinzugefügte PDFs bleiben bei `belege=None` ohne Hinweis außen vor. Die Startmeldung zeigt, wie viele Belege ausgewählt sind.

## Messablauf und Zeiten

Das Labor liest Prompts, Schemas und Modelleinstellungen einmal beim Start. Änderungen am Katalog wirken erst beim nächsten Start.

Es geht für jedes Modell eine Variante nach der anderen durch. Vor der ersten offenen Messung je Modell lädt es das Modell mit der synthetischen Rechnung SYN-19. Ist SYN-19 selbst zuerst an der Reihe, verwendet es SYN-01. Ein bereits vollständiger Lauf braucht keinen Aufwärmaufruf.

Der Aufwärmaufruf zählt für die Auswertung nicht mit. Schlägt er fehl, vermerkt das Labor die Ursache bei der ersten anschließenden Messung. Beim Fortsetzen wärmt es nur Modelle mit offenen Messungen erneut auf.

In jeder neuen Messdatei steht unter `leistung`, wie lange der Weg vom Öffnen der PDF bis zur Antwort dauerte. Die JSON-Prüfung folgt erst in der Auswertung. `umgebung.json` im Laufordner enthält die verwendete Auflösung, die Ollama-Version sowie Angaben zur Grafikkarte und zu den geladenen Modellen. Die [Systematik](SYSTEMATIK.md) erklärt die einzelnen Werte.

### Zeiten in Excel lesen

- **Messzeiten** zeigt jeden gespeicherten Modellaufruf einmal. Filtere nach `regulaer`, um die Aufrufe für die Zeitkennzahlen zu sehen. Die Spalte `cache` unterscheidet `mit`, `ohne` und `unbekannt`.
- **Zeitübersicht** fasst die Aufrufe je Modell und Variante zusammen. Wähle in `seitenklasse` entweder `Gesamt` oder die gewünschte Seitenzahl. Spalten mit `bis_antwort` messen vom Öffnen der PDF bis zur Antwort, Spalten mit `inferenz` nur die Rechenzeit von Ollama ohne Laden. Die Spalte `sekunden_median` in der Rangliste enthält dagegen die Gesamtdauer laut Ollama und berücksichtigt alle Aufrufe mit einer Dauer.

Ein technischer Fehler, ein Abbruch am Tokenlimit oder unbrauchbares JSON zählt als Fehlschlag. Fehlschläge, fehlende Pflichtschlüssel, Wartezeiten nach Verbindungsfehlern und fehlgeschlagenes Aufwärmen schließen den Aufruf aus den Zeitkennzahlen aus. Eine Antwort mit allen Schlüsseln kann fachlich falsch sein und trotzdem eine reguläre Zeit liefern.

Ohne GPU-Aufzeichnung bleiben die Speicherwerte leer. Fehlt in einer Messdatei ein einzelner Messwert, bleibt nur dieser leer. Fehlt eine Pflichtangabe wie die Seitenzahl, zählt die Messung in der Rangliste, aber nicht in den Zeitblättern. Das Labor meldet, wie viele Messungen das betrifft. Ohne Leistungsdaten bleiben die drei bisherigen Excel-Blätter erhalten. Für neue Zeitblätter genügt es, einen Lauf mit vorhandenen Leistungsdaten erneut auszuwerten.

## Grafikspeicher aufzeichnen

1. Öffne ein zweites PowerShell-Fenster im Laborordner. Verwende den Namen des aktiven Plans aus [versuchsplan.py](versuchsplan.py). Für `vergleich01` lautet der Befehl

   ```powershell
   .\grafikspeicher.ps1 vergleich01
   ```

2. Warte kurz, damit die erste Probe vor der ersten Messung liegt. Starte dann im ersten Fenster `python main.py`.
3. Beende die Aufzeichnung nach dem Messlauf im zweiten Fenster mit **Strg+C**. Starte sie beim Fortsetzen des Versuchs unter demselben Plannamen erneut.

[grafikspeicher.ps1](grafikspeicher.ps1) ruft `nvidia-smi` für GPU 0 auf. Jeder Start erzeugt im Laufordner eine eigene `gpu_*.csv`. Das Fenster zeigt den Pfad an. Die Aufzeichnung umfasst den Speicher aller Programme auf der Karte. Die CSV-Dateien bleiben unabhängig vom Excel-Bericht erhalten.

## Gut zu wissen

- Ein Neustart überspringt jede vorhandene Messdatei, auch einen gespeicherten Fehler. Während des Schreibens endet der Dateiname auf `.json.tmp`. Nach einem Abbruch genügt ein Neustart, um diese Messung zu wiederholen.
- Bei einer unlesbaren oder falsch aufgebauten Messdatei zeigt das Labor den Pfad und überspringt die Datei. Bei einem eigenen Lauf die Datei umbenennen und den Lauf erneut starten. Das Archiv bleibt unverändert.
- Bei fehlenden Messdateien erscheint ein Zwischenstand in Planreihenfolge. `gemessen` und `geplant` zeigen den Umfang je Variante. Ohne Messung bleibt die Quote offen.
- Beim erneuten Auswerten entfernt das Labor für jede Variante im Plan ohne lesbare Messung das alte Diagramm `felder_<Variante>.png`. Fehlen alle Messungen, entfernt es auch `auswertung.xlsx` und `rangliste.png`. Bewahre eigene Kopien unter anderen Namen auf.
- `messungen_komplett` zählt Modellaufrufe mit acht richtigen Feldern. Ein Beleg kann bei fünf Modellen bis zu fünfmal zählen.
- Ist Ollama nicht erreichbar, wartet das Programm und versucht es erneut. Die Wartezeit steht im Plan.
- Meldet Ollama einen Fehler oder läuft das Zeitlimit ab, wird das gespeichert. Alle acht Felder zählen dann als „Technisch fehlend“. Zum Wiederholen die Messdatei unter `laeufe` löschen.
- Am Tokenlimit bleibt die Teilantwort zur Fehlersuche erhalten. Sie erhält keine Treffer. Bei technischen Fehlern, ungültigem JSON, doppelten Schlüsseln oder fehlenden Feldern erklärt die Spalte `ursache` den Grund.

## Ein Modell ergänzen

Für ein Modell mit bekanntem Nachrichtenformat genügt ein Eintrag in [katalog/modelle.json](katalog/modelle.json). Kopiere einen passenden Eintrag und passe Modellname und Optionen an. Verwende den neuen Katalognamen im Versuchsplan.

| `nachrichtenformat` | So erhält das Modell die Aufgabe |
|---|---|
| `standard` | Systemtext und Auftrag mit eingebettetem Schema |
| `granite` | Wie `standard`. Nur bei Prompt A bleibt der englische Zusatz aus der ersten Versuchsreihe erhalten. |
| `nuextract` | Vorlage und Anweisung als eigene Nachrichten. Nur dieses Format braucht `template.json` aus dem Ordner des Schemas. |

Unabhängig davon legt `format` fest, was Ollama bei der Antwort erzwingt. `schema` gibt das vollständige Schema vor, `json` verlangt gültiges JSON.

## Prüfen, ob die Auswertung noch stimmt

```powershell
python pruefe_archiv.py
```

Zuerst prüft das Programm die Referenzdatei `ergebnisse/archiv/feldwerte.csv`. Jede im Plan `archiv900` erwartete Kombination aus Modell, Beleg, Variante und Feld muss genau einmal vorkommen. Bei fehlenden, zusätzlichen oder doppelten Einträgen zeigt das Programm Beispiele und stoppt.

Danach beurteilt es die 900 Archivantworten neu und vergleicht alle 7.200 Urteile mit den früheren. Zum Schluss prüft es [Sonderfälle](sonderfaelle.py) wie doppelte Schlüssel, beschädigte Messdateien und veraltete Diagramme.

Die Prüfung läuft ohne Ollama. Sie legt Testdateien in einem temporären Ordner an und entfernt ihn anschließend. Deine Messungen und Berichte bleiben unverändert.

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

Das Labor liest `../optimierung/messungen/haupt` (Archivantworten) und `../../rechnungen_synthetisch` (Belege und Referenzwerte). Es ändert dort nichts. Die Archivprüfung braucht außerdem `ergebnisse/archiv/feldwerte.csv`. Das Archiv und diese Datei liegen nicht im Repository. Ohne sie entfallen nur die Archivprüfung und der Plan `archiv900`. Der Ordner `versuchslabor` wird zum Ausführen nicht gebraucht.

Weitere Unterlagen: [Aufbau](SYSTEMATIK.md) · [Python-Leitfaden](../versuchslabor/python_coding_leitfaden_f_r_prototypen.md) · [Versuchsplan der ersten Reihe](../optimierung/Protokoll.md) · [Sonderfälle](../optimierung/fehler/Sonderfaelle.md)
