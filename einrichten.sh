#!/usr/bin/env bash
# Richtet das Labor nach dem Herunterladen ein und prüft die Auswertung, falls das Archiv da ist.
#
# Start in Git Bash oder unter Linux:  bash einrichten.sh
# Ein erneuter Start schadet nicht. Vorhandenes bleibt erhalten.

# set -e beendet das Skript beim ersten Befehl, der fehlschlägt.
set -e
# $0 ist der Pfad dieses Skripts, dirname liefert den Ordner. So klappt der Start von überall.
cd "$(dirname "$0")"

# 1. Virtuelle Umgebung mit Python 3.11 anlegen
echo "Virtuelle Umgebung .venv wird angelegt."
# In OSTYPE steht das Betriebssystem. Git Bash unter Windows meldet sich als msys.
if [ "$OSTYPE" = "msys" ]; then
    py -3.11 -m venv .venv
    python_der_umgebung=".venv/Scripts/python.exe"
    aktivierung="source .venv/Scripts/activate"
else
    python3.11 -m venv .venv
    python_der_umgebung=".venv/bin/python"
    aktivierung="source .venv/bin/activate"
fi

# 2. Pakete installieren
echo "Pakete aus requirements.txt werden installiert. Das kann einige Minuten dauern."
"$python_der_umgebung" -m pip install --quiet --disable-pip-version-check -r requirements.txt
echo "Pakete sind installiert. Umgebung im Terminal aktivieren: $aktivierung"

# 3. Belege und Referenzwerte suchen
# Sie liegen außerhalb des Labors und werden deshalb nicht mit heruntergeladen.
# -d prüft, ob es den Ordner gibt.
if [ ! -d "../../rechnungen_synthetisch" ]; then
    echo "Der Ordner ../../rechnungen_synthetisch fehlt. Kopiere ihn dorthin und starte das Skript erneut."
    exit 1
fi

# 4. Auswertung mit dem Archiv prüfen ##archivdatentest werden langfirstig entfernt. bleiben solange die codebase gebaut wird
# Das Archiv liegt nicht im Repository. Messen und Auswerten klappt auch ohne.
# -f prüft, ob es die Datei gibt.
if [ -d "../optimierung/messungen/haupt" ] && [ -f "ergebnisse/archiv/feldwerte.csv" ]; then
    "$python_der_umgebung" pruefe_archiv.py
else
    echo "Das Archiv ist nicht vollständig vorhanden. Die Archivprüfung entfällt."
fi
echo "Das Labor ist eingerichtet. Zum Messen brauchst du noch Ollama und die Modelle aus katalog/modelle.json."
