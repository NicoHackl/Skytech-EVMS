# Architektur

**Stand: 07.12.2026. Zielbild; implementiert ist P5a ohne Provider-Kopplung.**

## Add-on (P5a)

Python 3.11 mit aiohttp (`app/`), Oberfläche React + TypeScript + Vite (`web/`, Bundle in
`app/static/`), Home-Assistant-Design. `store.py` hält Fahrzeuge, Merkmale und Plätze führend
in `/data/evms.json` (atomar geschrieben) samt Postausgang; `sync.py` überträgt ihn jede
Minute und nach jeder Änderung über `insight_client.py` (Rolle `skytech_evms`) nach Data
Insight. `supervisor_client.py` liest nur: Add-on-Angaben, den Data-Insight-Host und
`sensor.hems_schnittstelle` für die Ladepunkte mit Anbindung EVMS. Die Seite „Ladeenergie“
liest die Monatssummen aus `v_evms_vorgang_tag` (`GET api/auswertung?monat=JJJJ-MM`). Keine Schreibvorgänge
in Home Assistant, kein `sensor.evms_schnittstelle` vor P5b.

```text
HEMS ── Wattbudget ──► EVMS ── zugeordnetes Wattbudget ──► Wallbox-Provider ──► Wallbox
HEMS ◄── Rückmeldung ─ EVMS ◄── Messung / Grenzen / RFID ─ Wallbox-Provider
                      │
                      └── Fahrzeuge / Zuordnungen / Ladehistorie ──► Data Insight
```

Alternativen: HEMS → Wallbox-Provider und HEMS → eigene HA-Automation.
HEMS regelt Überschuss und Prioritäten. EVMS besitzt Fahrzeugidentitäten und
Zuordnungen. Der Provider besitzt die technischen Ladeabläufe und Herstellerprotokolle.
Eine HA-Automation übernimmt bei direkter Eigenanbindung dieselben Pflichten wie der Provider.
Der Battery-Provider bleibt für stationäre Speicher zuständig.

## Ladeziele

Je unabhängig steuerbarem Anschluss gibt es im HEMS einen virtuellen Ladepunkt.
EVMS verbindet ihn bei der Einrichtung mit dem physischen Anschluss. Beim
Anstecken kommt die Zuordnung für den aktuellen Vorgang hinzu. Der virtuelle
Fahrzeugplatz trägt die Helfer und bleibt bei einem Fahrzeugwechsel bestehen.

Am Ladepunkt wird gewählt, ob Ladepunkt- oder Fahrzeugwerte für Priorität und
Plan gelten. Der Befehlsweg und die technischen Grenzen gelten in beiden Fällen.
Die Zugangsart ist separat wählbar. Im freien Modus kann ein Gast mit den
Ladepunkteinstellungen laden. Im Modus für bekannte Fahrzeuge muss EVMS das Auto
eindeutig zuordnen können.

[HEMS–EVMS-Vertrag](../contract/contract_hems_evms/contract_hems_evms.md) ·
[Fahrzeugwechsel und Gasthistorie](datenmodell.md)

## Zustände und Ausfälle

Das HEMS erwartet vollständige, regelmäßig erneuerte Rückmeldungen.
Ladepausen, Verbindungsverlust und tatsächliches Abstecken sind getrennte Zustände.
Ein Messausfall beendet nicht automatisch einen Ladevorgang.

Für jeden Anschluss ist exakt ein Steuerungsweg konfiguriert. Kein automatischer
Wechsel von EVMS auf direkte HEMS-Steuerung bei einem Ausfall. Eine neue Zuordnung
entwertet alte Budgets; der Empfänger akzeptiert positive Vorgaben erst mit passender
Zuordnungskennung und frischem HEMS-Commit.

Data Insight liegt außerhalb der Regelkette. Ein dauerhafter lokaler Puffer für
Konfiguration, laufende Sitzungen und noch nicht bestätigte Übertragungen ist empfohlen,
seine konkrete Ausführung und Grenzen sind vor der Implementierung zu entscheiden.
Ohne nachweisbar gültige Zuordnung wird nach einem Neustart keine Ladung freigegeben.

## Gegenstellen ohne zusätzliche Direktverbindung

Energy Pilot bleibt strategischer Planer über HEMS. Ladeziele und Abfahrtszeiten sind
noch nicht Teil des beschlossenen Erstumfangs; kein neuer direkter EVMS–EP-Vertrag.
Powerflow-Card liest weiter HEMS-Anzeigedaten. OmniAI hat keine Rolle im Echtzeit-Regelweg.
