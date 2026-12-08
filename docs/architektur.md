# Architektur

**Stand: 08.12.2026. Implementiert sind P5a und P5b (Add-on 0.2.0); Hardware offen.**

## Add-on

Python 3.11 mit aiohttp (`app/`), Oberfläche React + TypeScript + Vite (`web/`, Bundle in
`app/static/`), Home-Assistant-Design. `store.py` hält Fahrzeuge, Merkmale und Plätze führend
in `/data/evms.json` (atomar geschrieben) samt Postausgang; `sync.py` überträgt ihn jede
Minute und nach jeder Änderung über `insight_client.py` (Rolle `skytech_evms`) nach Data
Insight. `supervisor_client.py` liest Add-on-Angaben, den Data-Insight-Host und HA-Zustände;
geschrieben wird in Home Assistant nur `sensor.evms_schnittstelle`. Die Seite „Ladeenergie“
liest die Monatssummen aus `v_evms_vorgang_tag` (`GET api/auswertung?monat=JJJJ-MM`).

**Ladevermittlung (P5b).** `ha_link.py` liest alle 2 s die Schnittstellen von Provider und HEMS,
den Watt-Helfer je verknüpftem Ladepunkt und die Helfer des Fahrzeugplatzes, lässt
`charging.py` rechnen und veröffentlicht `sensor.evms_schnittstelle` bei jeder Änderung,
spätestens alle 10 s (`evms_zyklus_zaehler`, Intervall 10 s). Antwortet Home Assistant nicht,
bleibt der Zähler stehen; Provider und HEMS stoppen nach ihrer Frist. `charging.py` führt je
Paar HEMS-Präfix ↔ Anschluss:

- **Vorgang** vom Anstecken bis zum Abstecken, abgelegt in `/data/evms.json` (`laufend`),
  nach Data Insight ab der Zulassung als Revisionen (`evms_vorgang_schreiben`).
- **Erkennung** zuerst über `<a>_fahrzeugkennung` der Wallbox (Merkmal „Fahrzeugkennung“),
  sonst über `<a>_rfid_scan` im Fenster `rfid_fenster_s` (Option, 120 s) vor dem Anstecken bis
  zum Abstecken; unbekannte Kennungen werden ignoriert, eine Karte, deren Fahrzeug schon an
  einem anderen Ladepunkt lädt, ergibt nur einen Hinweis. Ein Fahrzeug ohne Platz lädt als Gast.
- **Zulassung** nach dem Zugang des HEMS-Ladepunkts; **Rückmeldung** an das HEMS mit
  verrechneten Grenzen, Freigabe, Sperrgrund und Fahrzeugwerten; **Budget** an den Provider
  aus dem HEMS-Helfer (Watt-Ladeprotokoll 1, Pflicht 4), höchstens das wirksame Maximum.
- **Wiederanlauf:** gleiche Provider-Zuordnung und gesteckt ⇒ Vorgang fortsetzen, neue
  EVMS-`zuordnung_id`; sonst Ende zum letzten gesicherten Zeitpunkt (höchstens 1 min alt).

Die Seite „Fahrzeuge“ führt durch die Ersteinrichtung (Merkmal, Platz, Helfer oder Ersatzwerte,
YAML der Helfer, `GET api/fahrzeuge/{id}/einrichtung`). Die Seite „Ladepunkte“ verknüpft HEMS-Ladepunkt und Anschluss, zeigt den Live-Zustand und
ordnet Vorgänge um; „Fahrzeugplätze“ pflegt die Ersatzwerte je Platz.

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

Data Insight liegt außerhalb der Regelkette. Konfiguration, laufende Vorgänge und noch nicht
bestätigte Übertragungen liegen in `/data/evms.json` (F-09). Nach einem Neustart meldet EVMS
eine neue Zuordnungskennung; positive Budgets gibt es erst nach frischer Bestätigung durch das HEMS.

## Gegenstellen ohne zusätzliche Direktverbindung

Energy Pilot bleibt strategischer Planer über HEMS. Ladeziele und Abfahrtszeiten sind
noch nicht Teil des beschlossenen Erstumfangs; kein neuer direkter EVMS–EP-Vertrag.
Powerflow-Card liest weiter HEMS-Anzeigedaten. OmniAI hat keine Rolle im Echtzeit-Regelweg.
