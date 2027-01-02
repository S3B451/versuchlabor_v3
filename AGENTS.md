# Versuchslabor Rechnungsextraktion, Fassung 3

Lokale Bildmodelle (über Ollama) lesen deutsche Rechnungen aus und geben acht Felder als JSON zurück. Das Labor vergleicht, welcher Prompt mit welchem Schema die meisten Felder richtig liefert.

Das ist ein Versuchsaufbau, kein Produkt. **Lesbarkeit geht vor Absicherung.** Der Nutzer kann programmieren, lernt Python aber noch und betreut das Labor allein. Er soll jede Zeile beim ersten Lesen verstehen.

Welche Datei was macht, steht in `SYSTEMATIK.md`, die Bedienung in `README.md`.

Möchte jemand die Codebase kennenlernen, führe ihn mit `human_onboarding.md`. Lies die Datei nur dafür oder zur Pflege.

## Ablauf bei Codeänderungen

1. Lies im [Python-Leitfaden](../versuchslabor/python_coding_leitfaden_f_r_prototypen_v2.md) die Abschnitte, die zur Aufgabe passen (Tabelle unten).
2. Ändere nur, was die Aufgabe verlangt. Aufräumen und Umbauen sind eigene Schritte.
3. Vergleiche deine geänderten Zeilen mit den Regeln unten.
4. Starte die passenden Prüfungen aus dem Abschnitt „Prüfen“.
5. Nenne in der Antwort das Ergebnis der Prüfungen und jede bewusste Abweichung vom Leitfaden.

Der Leitfaden gilt für mehrere Projekte und hat Vorrang vor dieser Datei. Sind die Regeln unten nur strenger, ist das gewollt. Findest du einen echten Widerspruch, melde ihn.

| Aufgabe | Abschnitte im Leitfaden |
|---|---|
| Neue Datei | „Reihenfolge nach Aufgabe“, „Woher kommt eine Funktion?“, „Dateien und Ordner“ |
| Neue oder geänderte Funktion | „Lesefluss“, „Namen und Sprache“, „Funktionen“, „Ausschreiben statt abkürzen“, „Typangaben“ |
| Neue Datenstruktur oder fester Wert | „Daten“, „Feste Werte und Wiederholung“ |
| Auswertung oder Kennzahl | „Fehlende Angaben unterscheiden“, „Tabellen“ |
| Ausgaben, Kommentare, Fehler | „Fehler“, „Meldungen“, „Kommentare und Dokumentation“ |

## Regeln für den Code

Der vorhandene Code folgt dem Leitfaden. Richte dich bei neuen Zeilen nach ihm.

Diese verbreiteten Gewohnheiten passen hier nicht:

| Nicht | Sondern |
|---|---|
| Englische Namen, Kommentare und Ausgaben | Deutsch. Vertraute Fachwörter wie `prompt`, `token` und `schema` bleiben. |
| `[x for x in ...]` und `a if b else c` | `for` und `if` ausschreiben |
| `from dateien import lade_json` | `import dateien`, dann `dateien.lade_json()`. Aus den Ordnern: `from auswerten import bewertung`. |
| Mehrere zusammengehörige Werte in einem Dictionary | Dataclass, die nur Werte enthält. Ausnahmen stehen im Leitfaden unter „Daten“. |
| Standardwerte für Argumente oder Felder | Jeden Wert dort nennen, wo er gilt |
| Typangaben an jeder Funktion | In Dataclasses immer, an Funktionen nur, wenn der Name nicht verrät, was zurückkommt |
| Eingaben prüfen, `raise`, eigene Fehlerklassen | Python meldet falsche Bedienung selbst. Geprüft wird nur, was sonst unbemerkt falsche Ergebnisse liefert oder einen Lauf erst nach Stunden abbricht. |
| `try` zur Vorsicht | `try` nur bei Störungen von außen: Ollama fällt aus, ein Modell liefert unbrauchbares JSON |
| Lange Funktionen in kleine Helfer zerlegen | Eine eigene Funktion nur, wenn sie mehrfach gebraucht wird, ein eigenes Thema hat oder störende Technik versteckt |
| Verkettete pandas-Befehle | Ein Befehl je Zeile, jedes Zwischenergebnis mit Namen |
| Docstring mit `Args` und `Returns` | Ein deutscher Satz, der mit einem Verb beginnt. Bei Umwandlungen dazu ein Beispiel. |
| Kommandozeilenargumente, Klassen mit Methoden, Vererbung | Einfache Funktionen, gestartet über `main.py` |
| Funktionen, Optionen oder Dateien auf Vorrat | Nur bauen, was die Aufgabe braucht |

Außerdem gilt:

- Abläufe von oben nach unten lesbar halten, mit nummerierten Schritten als Kommentar: `# 1. Gespeicherte Messungen laden`.
- Höchstens drei Schleifen ineinander, und drei nur zum Aufzählen von Modell, Beleg und Variante.
- Funktionen beginnen mit einem Verb: `lade_messungen`, `beurteile_feld`. Für dieselbe Tätigkeit dasselbe Verb nehmen.
- Eine Sache heißt überall gleich. Die Begriffe stehen unten. Leere Namen wie `daten`, `ergebnis` oder `temp` vermeiden.
- Ein umgewandelter Wert bekommt einen neuen Namen: `soll_einheitlich = normalisierung.vereinheitliche(feld, soll)`.
- Argumente in der Reihenfolge `plan`, `modell`, `beleg`, `variante`. Ab vier Argumenten die Namen dazuschreiben.
- Fehlender Schlüssel, `null` und technischer Fehler sind drei verschiedene Dinge. Bei der Ausgabe eines Modells nie mit `.get()` zusammenwerfen, bevor das Urteil feststeht.
- Weniger bekannte Python- und Bibliotheksbefehle beim ersten Auftreten in der Datei kurz erklären. `len()` oder `print()` nicht.
- `messen` und `auswerten` importieren sich nicht gegenseitig. Gemeinsames liegt im Hauptordner.
- Eine Datei heißt nie wie eine Variable, ein Ordner oder eine Bibliothek.
- Erst nach einer vorhandenen Bibliothek suchen, dann selbst schreiben. Neue Pakete mit Version in `requirements.txt` eintragen.
- Neue Dateien in `SYSTEMATIK.md` eintragen.
- Nennt `human_onboarding.md` die geänderte Stelle, prüfe dort Verweis, Erklärung und „Gilt, solange“.

### Bewusste Entscheidungen

Diese Stellen bleiben so, auch wenn sie von einer Regel oben oder vom Leitfaden abweichen:

- `bewertung.lies_antwort` bekommt nur den Antworttext, nicht die ganze Messung. Einen technischen Fehler prüft vorher `pruefe_messung`. So lassen sich beide Schritte einzeln testen.
- `normalisierung.vereinheitliche` prüft mit `isinstance`, ob die IBAN eine Liste ist. Modelle liefern manchmal einen einzelnen Text. Bei einer Zahl würde die Auswertung sonst abstürzen.
- `belegauswahl.pruefe_eingaben` prüft Plan und Belege vor dem Messen und bricht mit einer Meldung ab. Ohne diese Prüfung fiele eine unlesbare PDF erst nach Stunden auf.
- `belege.json` bleibt beim Lesen ein Dictionary. Bei zwei Werten brächte eine Dataclass nur mehr Zeilen.
- Das Labor prüft beim Neustart nicht, ob sich Prompt, Schema, Modelleinstellungen, Auflösung oder Zeitlimit geändert haben. Der Nutzer legt das selbst fest und vergibt dann einen neuen Plannamen.
- `messwerte.Leistung` hat Standardwerte. Vor dem Aufruf ist noch nichts gemessen. Ohne Standardwerte müsste jedes Feld ein zweites Mal mit `None` dastehen.
- Testfunktionen beginnen mit `test_` statt mit einem Verb. Nur so findet pytest sie. Die Dateien in `tests/` dürfen `messen` und `auswerten` importieren.
- `main.py` startet auch bei einem Import sofort. So bleibt die Datei ein einfacher Ablauf. Importiere sie deshalb nirgends.

## Prüfen

`python main.py` ist keine Prüfung. Es misst fehlende Antworten, belegt die Grafikkarte und kann Stunden dauern. Starte es nur, wenn der Nutzer messen möchte.

| Geändert | Prüfung |
|---|---|
| Jede Python-Datei | `python -m ruff check .` und `python -m ruff format --check .` |
| Jede Python-Datei außer `main.py` und alles in `katalog/` | `python -m pytest` |
| Prüfungen in `belegauswahl.py` | Dafür gibt es keinen Test. Sag das dem Nutzer und probiere die geänderte Prüfung mit einem Testordner aus. |
| Alles in `messen/` und `messwerte.py` | Der Modellaufruf selbst lässt sich ohne Ollama nicht prüfen. Sag das dem Nutzer und schlage einen Plan mit einem Beleg und neuem Namen vor. |

Die Tests in `tests/` brauchen kein Ollama und legen Messdateien und Berichte nur in einem temporären Ordner an. `python -m pytest -k test_betraege` startet einen einzelnen Test.

Für die Auswertung gibt es keine weitere Prüfung. Ergänze deshalb bei jeder neuen Regel ein `assert`, das ohne die Regel fehlschlägt. Schlägt ein vorhandenes `assert` ohne Auftrag fehl, ist das ein Fehler im Code. Passe dann nicht die Prüfung an. War die Änderung beabsichtigt, zeige dem Nutzer die Unterschiede.

Unter Linux kann Ruff zusätzlich `EXE002` melden. Das liegt an den Dateirechten eingebundener Windows-Ordner, nicht am Code.

## Begriffe

- **Variante**: ein Ordner in `katalog/varianten` mit `system.txt`, `prompt.txt`, `schema.json` und `template.json` (nur für NuExtract). `F_mit_B` heißt: Prompt aus F, Schema aus B.
- **Beleg**: eine PDF aus dem gewählten Batch. Die Beleg-ID ist der Dateiname ohne Endung. Nur `synthetisch` übersetzt Nummern wie 4 in `SYN-04`.
- **Batch**: Eigene PDFs liegen in `eingaben/<Batch>/belege/`. `belege=None` wählt alle PDFs aus. Die Auswahl in `laeufe/<Plan>/belege.json` bleibt beim Neustart bestehen. Bei anderer Auswahl einen neuen Plannamen verwenden.
- **Referenzwerte**: die richtigen Werte eines Belegs als JSON in `eingaben/<Batch>/referenzen/`, bei `synthetisch` neben der PDF. Ein einzelner Wert heißt im Code `soll`, der Wert des Modells `ist`.
- **Messung**: ein Modellaufruf für einen Beleg mit einer Variante. Gespeichert wird die Antwort oder ein technischer Fehler.
- **Lauf**: alle Messungen eines Plans.
- **Antwort** und **Ausgabe**: Die Antwort ist der Text des Modells. Die Ausgabe sind die daraus gelesenen Felder.
- **richtig**: gleich nach der Normalisierung. **exakt**: gleich ohne Normalisierung.

## Wo ändere ich was?

| Aufgabe | Stelle |
|---|---|
| Neuer Versuch | Plan in `versuchsplan.py` ergänzen und oben in `waehle_plan` eintragen |
| Andere Auflösung, anderes Zeitlimit | im Plan in `versuchsplan.py`, mit neuem Plannamen |
| Neuer Prompt oder neues Schema | neuer Ordner in `katalog/varianten`, zum Beispiel J |
| Neues Modell | `katalog/modelle.json`, bei eigenem Nachrichtenformat auch `messen/anfragebau.py` |
| Auswahl und Prüfung der Belege | `belegauswahl.py` |
| Andere Schreibweise zulassen | `auswerten/normalisierung.py` |
| Treffer und Qualitätsübersicht | `auswerten/zaehlung.py` |
| Zeitwerte in Excel | `auswerten/zeiten.py` |
| Gespeicherte Leistungswerte | `messwerte.py`, eingetragen in `messen/`, gelesen in `auswerten/laden.py` |
| Excel-Export | `auswerten/bericht.py` |

## Vorsicht

- `../optimierung` und `../../rechnungen_synthetisch` nur lesen. Dort liegen die Originaldaten.
- `../versuchslabor` ist die vorige Fassung. Ändere dort nichts ohne Auftrag. Gebraucht wird daraus nur der Leitfaden.
- Varianten A bis I nicht ändern. Der Bericht der ersten Versuchsreihe gehört zu genau diesen Texten.
- Beim Messen wird jede vorhandene Messdatei übersprungen, auch ein gespeicherter Fehler. Nach einer Änderung an Prompt, Schema, `modelle.json`, `messen/anfragebau.py`, der Auflösung oder dem Zeitlimit braucht der Plan einen neuen Namen. Sonst bleiben alte Antworten ohne Hinweis stehen oder mischen sich mit neuen. Erinnere den Nutzer nach einer solchen Änderung daran. Neue Modelle und Varianten dürfen im selben Plan dazukommen.
- Die Referenzwerte dürfen nur beim Auswerten und Prüfen gelesen werden, nie beim Messen oder in einem Prompt.
- `ergebnisse/archiv` und `ergebnisse/archiv900` enthalten die Ergebnisse der ersten Versuchsreihe. Das Labor kann sie nicht neu erstellen. Nicht überschreiben, also keinen Plan so nennen.
- Die vorhandenen `try`-Blöcke bleiben: `messen/ollama_aufruf.py` hält Läufe über Nacht am Leben, `auswerten/bewertung.py` fängt unbrauchbares JSON der Modelle ab und `auswerten/normalisierung.py` lässt ungültige Kalendertage unverändert.
- Prompts und fachliche Regeln nicht ungefragt bewerten oder umschreiben. Grobe Fehler melden.

Entwickelt für Windows und Python 3.11.
