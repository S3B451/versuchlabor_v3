# Versuchslabor für Rechnungsdaten, Fassung 2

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
3. Das Labor starten. Es befragt erst die Modelle und wertet dann die Messungen aus.

   ```powershell
   python main.py
   ```

Das Ergebnis liegt in `ergebnisse/<Name des Plans>`: `auswertung.xlsx` mit Rangliste, Fehlern und allen Werten, dazu die Diagramme.

**Archiv prüfen.** Für den Plan `archiv900` entfällt der Messschritt automatisch. Das Archiv bleibt auch dann unverändert, wenn eine Datei fehlt. Ollama wird dafür nicht gebraucht.

**Eigene Läufe nur auswerten.** In [main.py](main.py) die Zeile `messen.ablauf.messe_modelle(plan)` auskommentieren. Ollama wird dann nicht gebraucht.

## Neuen Plan anlegen

In `versuchsplan.py` einen vorhandenen Plan kopieren, umbenennen und anpassen. Der Eintrag `name` bestimmt den Ordner.

- `"G"` nimmt Prompt und Schema aus `katalog/varianten/G`.
- `"F_mit_B"` nimmt den Prompt aus F und das Schema aus B.
- `messordner` bleibt `None`. Nur `archiv900` nennt dort einen eigenen Ordner.
- Wer Prompt, Schema, Auflösung oder eine Modelleinstellung ändert, gibt dem Plan einen neuen Namen. Sonst mischen sich alte und neue Messungen.

## Gut zu wissen

- Ein Neustart überspringt jede vorhandene Messdatei, auch einen gespeicherten Fehler. Während des Schreibens endet der Dateiname auf `.json.tmp`. Nach einem Abbruch genügt ein Neustart, um diese Messung zu wiederholen.
- Bei einer unlesbaren oder falsch aufgebauten Messdatei zeigt das Labor den Pfad und überspringt die Datei. Bei einem eigenen Lauf die Datei umbenennen und den Lauf erneut starten. Das Archiv bleibt unverändert.
- Bei fehlenden Messdateien erscheint ein Zwischenstand in Planreihenfolge. `gemessen` und `geplant` zeigen den Umfang je Variante. Ohne Messung bleibt die Quote offen.
- Beim erneuten Auswerten entfernt das Labor für jede Variante im Plan ohne lesbare Messung das alte Diagramm `felder_<Variante>.png`. Fehlen alle Messungen, entfernt es auch `auswertung.xlsx` und `rangliste.png`. Bewahre eigene Kopien unter anderen Namen auf.
- `messungen_komplett` zählt Modellaufrufe mit acht richtigen Feldern. Ein Beleg kann bei fünf Modellen bis zu fünfmal zählen.
- Ist Ollama nicht erreichbar, wartet das Programm und versucht es erneut. Die Wartezeit steht im Plan.
- Meldet Ollama einen Fehler oder läuft das Zeitlimit ab, wird das gespeichert. Alle acht Felder zählen dann als „Technisch fehlend“. Zum Wiederholen die Messdatei unter `laeufe` löschen.
- Am Tokenlimit bleibt die Teilantwort zur Fehlersuche erhalten. Sie erhält keine Treffer. Bei technischen Fehlern, ungültigem JSON, doppelten Schlüsseln oder fehlenden Feldern erklärt die Spalte `ursache` den Grund.
- Für ein neues Modell den Eintrag in [katalog/modelle.json](katalog/modelle.json) ergänzen. Eigene Nachrichtenformate stehen in [messen/anfragebau.py](messen/anfragebau.py).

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
