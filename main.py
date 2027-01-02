"""Befragt die Modelle und wertet danach die gespeicherten Messungen aus.

Der Aufruf python main.py startet den in versuchsplan.py gewählten Plan.
"""

import auswerten.ablauf
import dateien
import messen.ablauf
import versuchsplan

plan = versuchsplan.waehle_plan()

# 1. Modelle befragen
# Jede vorhandene Messdatei wird übersprungen, auch ein gespeicherter Fehler.
# Zum reinen Auswerten die nächste Zeile auskommentieren.
messen.ablauf.messe_modelle(plan)

# 2. Messungen auswerten
auswerten.ablauf.werte_messungen_aus(plan, dateien.ERGEBNISSE / plan.name)
