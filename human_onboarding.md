# Wie das Versuchslabor funktioniert

Du führst auf Deutsch durch den Code. Dein Gegenüber kann programmieren, kennt aber weder Python noch das Projekt.

Zuletzt komplett durchgegangen: noch nie

## So führst du

- Frage zuerst nach der vertrauten Programmiersprache und vergleiche Python damit.
- Lies vor jedem Schritt die genannten Stellen und prüfe „Gilt, solange“. Bei Abweichungen gilt der Code. Sag es dazu.
- Gib erst den Überblick. Zeige dann die entscheidenden Zeilen aus dem Code.
- Erkläre pro Antwort einen Schritt oder Teilschritt. Frage, was offen ist, und warte.
- Kehre nach Zwischenfragen zum offenen Punkt zurück. Der Mensch darf springen, pausieren und aufhören.
- Nutze die Begriffe aus `AGENTS.md` und erkläre Fachwörter beim ersten Auftreten.
- Lies nur: nichts ändern, nichts starten, keine Codekritik, keine Prüfungsfragen.
- Fasse am Ende den Weg vom Plan bis zum Bericht zusammen. Nenne offene Fragen und veraltete Stellen.

## 1. Was macht das Labor, und welcher Ordner ist wofür da?

- **Aufgabe** Das Labor prüft, welche Kombination aus Prompt und Schema die meisten Rechnungsfelder richtig liefert.
- **Zwei Hälften** `messen` befragt lokale Bildmodelle. `auswerten` vergleicht die Antworten mit den Referenzwerten.
- **Ordner** `katalog` enthält Prompts, Schemas und Modelleinstellungen, `laeufe` eigene Messungen und `ergebnisse` die Berichte.
  `laeufe` entsteht erst beim Messen.
- **Außerhalb** `../../rechnungen_synthetisch` enthält Belege und Referenzwerte, `../optimierung` die Antworten der ersten Versuchsreihe. Das Labor liest sie nicht mehr.
- **Hier anfangen** `SYSTEMATIK.md`, dann `main.py` und die Pfade in `dateien.py`
- **Gut zu wissen** In V3 liegen eigene Batches unter `eingaben/<Batch>/` mit den Unterordnern `belege` und `referenzen`.
- **Python** `LABOR / "katalog"` verbindet zwei Teile eines Pfads.
- **Gilt, solange** `dateien.py` alle diese Ordner festlegt.

## 2. Wo startet es, und woher weiß es, was zu tun ist?

- **Aufgabe** `main.py` wählt den Plan, lässt messen und danach auswerten.
- **Hier anfangen** `main.py`
- **Danach** `versuchsplan.py` → `waehle_plan`, `Versuchsplan`, dann `belegauswahl.py` → `lege_belege_fest`
- **Gut zu wissen** Mit `belege=None` wählt das Labor alle PDFs des Batches aus. Beim Neustart gilt die Auswahl in `laeufe/<Plan>/belege.json`. Nennt der Plan inzwischen andere Belege, stoppt das Labor. `F_mit_B` kombiniert Prompt F mit Schema B.
  Der Planname bestimmt die Unterordner in `laeufe` und `ergebnisse`.
- **Python** `import` macht ein Modul unter seinem Namen verfügbar. `@dataclass` bündelt hier die Plandaten.
- **Gilt, solange** Messung und Auswertung dieselbe Belegliste verwenden.

## 3. Wie werden die Modelle befragt?

- **Aufgabe** Für jedes Modell die Varianten der Reihe nach durchlaufen und pro Variante alle offenen Belege messen.
- **Hinein** Plan, PDF des Belegs, Prompt, Schema und Modelleinstellungen
- **Heraus** Eine JSON-Datei pro abgeschlossener Messung
- **Hier anfangen** `messen/ablauf.py` → `messe_modelle`
- **Danach**
  - Beim Start alle Anfragen bauen und die Versuchsbedingungen vergleichen → `messen/anfragebau.py` → `erstelle_anfragen`, `messen/laufumgebung.py` → `pruefe_versuchsbedingungen`
  - Je Modell die offenen Belege messen und das Modell vorher aufwärmen → `messen/ablauf.py` → `messe_offene_belege`, `waerme_modell_auf`
  - 3.1 Beleg messen → `messe_beleg` und `messen/pdf_bilder.py` → `wandle_beleg_um`
  - 3.2 So entsteht eine Anfrage → `messen/anfragebau.py` → `erstelle_anfrage`. In `katalog/modelle.json` bestimmt `nachrichtenformat` den Aufbau der Nachrichten und `format` die Vorgabe für die Antwort.
  - 3.3 Modell befragen → `messen/ollama_aufruf.py` → `befrage_modell`
  - 3.4 Messung sofort speichern → `dateien.py` → `speichere_json`
- **Gut zu wissen** `messen` überspringt jede vorhandene Messdatei. Geänderte Versuche brauchen deshalb einen neuen Plannamen. Neue Modelle und Varianten dürfen im selben Plan dazukommen.
  Ist Ollama unerreichbar, folgt ein neuer Versuch.
- **Python** `f"..."` setzt Werte in Text ein. `try` und `except` fangen bestimmte Fehler ab.
- **Gilt, solange** eigene Läufe nur fehlende Kombinationen messen und jede einzeln speichern.

## 4. Was wird dabei gespeichert?

- **Aufgabe** Die Messdatei enthält die Modellantwort oder einen technischen Fehler.
- **Hier anfangen** `SYSTEMATIK.md`, Abschnitt „Was in einer Messdatei steht“
- **Danach** `dateien.py` → `bestimme_messdatei`, `messen/ollama_aufruf.py` → `Messung`, `messwerte.py` → `Leistung`,
  `auswerten/laden.py` → `GespeicherteMessung`
- **Gut zu wissen** Neue Messdateien enthalten auch `leistung`. In `umgebung.json` stehen die Angaben zum Lauf. Für die Qualitätsauswertung genügen Messdateien, Belegliste und Referenzwerte.
- **Python** `str | None` steht für Text oder den Wert `None`. `is None` ergibt bei einem leeren Text `False`.
- **Gilt, solange** die Auswertung Modellantworten ausschließlich aus Messdateien liest.

## 5. Wie wird daraus ein Ergebnis?

- **Aufgabe** Felder beurteilen, Treffer zählen und den Bericht schreiben.
- **Hinein** Messdateien und Referenzwerte
- **Heraus** Excel-Datei und Diagramme in `ergebnisse`
- **Hier anfangen** `auswerten/ablauf.py` → `werte_messungen_aus`
- **Danach**
  - 5.1 Messungen laden → `auswerten/laden.py` → `lade_messungen`
  - 5.2 Felder vergleichen → `auswerten/ablauf.py` → `vergleiche_felder`, `auswerten/bewertung.py` → `beurteile_feld`
  - 5.3 Dabei Schreibweisen angleichen → `auswerten/normalisierung.py` → `vereinheitliche`
  - 5.4 Treffer zählen → `auswerten/zaehlung.py` → `erstelle_rangliste`
  - 5.5 Die Zeiten der Aufrufe auswerten → `auswerten/zeiten.py` → `erstelle_messzeit`, `erstelle_uebersicht`
  - 5.6 Bericht erstellen → `auswerten/bericht.py` → `schreibe_excel`, `zeichne_rangliste`, `zeichne_felder`
- **Gut zu wissen** Ein fehlendes Feld und `null` zählen verschieden. Die Prompts wurden an denselben Belegen entwickelt.
  Deshalb sagen die Quoten wenig über fremde Rechnungen.
- **Python** `if not messungen:` prüft hier, ob die Liste leer ist. Dann entfällt der Bericht.
- **Gilt, solange** die Trefferquote je Variante den Anteil der Treffer an allen bewerteten Feldern angibt.

## 6. Woran merkt man, dass noch alles stimmt?

- **Aufgabe** An ausgewählten Fällen prüfen, ob Auswertung und Neustart noch wie vorgesehen arbeiten.
- **Hier anfangen** `tests/test_bewertung.py` → `test_betraege`
- **Danach** `tests/test_ablauf.py` → `test_auswertung` wertet einen kleinen Testlauf vollständig aus.
- **Gut zu wissen** Die Tests brauchen kein Ollama. Vom Messen decken sie nur die Versuchsbedingungen ab.
- **Python** `assert` lässt den Test scheitern, wenn die Bedingung falsch ist. pytest findet Funktionen, die mit `test_` beginnen, und startet sie.
- **Gilt, solange** `python -m pytest` alle Tests im Ordner `tests` startet.

## 7. Wo ändere ich was?

- **Aufgabe** Frage nach der gewünschten Änderung. Zeige die zuständige Stelle und erkläre die passenden Prüfungen.
- **Hier anfangen** `AGENTS.md`, Abschnitte „Wo ändere ich was?“, „Prüfen“ und „Vorsicht“
- **Gut zu wissen** Originaldaten und Varianten A bis I bewahren. Der Bericht der ersten Versuchsreihe gehört zu genau diesen Varianten.
- **Gilt, solange** `AGENTS.md` diese drei Abschnitte enthält.
