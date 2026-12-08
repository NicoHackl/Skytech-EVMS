# Skytech EVMS

**Electric Vehicle Management System** — geplantes Home-Assistant-Add-on für
Fahrzeugverwaltung, RFID-Zuordnung, Ladevermittlung und Ladeauswertungen.

**Stand 08.12.2026: Add-on in Version 0.2.0 (P5a, P5b).** Verwaltet Fahrzeuge,
Erkennungsmerkmale und Fahrzeugplätze im Ingress, verknüpft HEMS-Ladepunkte mit den
Anschlüssen des Wallbox-Providers, erkennt Fahrzeuge per RFID, vermittelt die Wattbudgets,
veröffentlicht `sensor.evms_schnittstelle` und überträgt Ladevorgänge nach Data Insight.
In Software getestet, an der go-e noch nicht abgenommen. Noch nicht veröffentlicht.

## Entwicklung

| Zweck | Befehl |
|---|---|
| Tests | `pytest -q` (Integration gegen Data Insight mit `EVMS_INSIGHT_TEST_DSN`) |
| Linting | `ruff check app tests` |
| Oberfläche | `cd web && npm run build` (schreibt nach `app/static/`, Bundle wird eingecheckt) |
| Vertragskopien | `python3 scripts/check_contracts.py` |

## Zielbild

- HEMS verteilt ein Leistungsbudget in Watt je Ladeziel.
- EVMS verknüpft HEMS-Ladepunkt und physischen Anschluss. Es verwaltet dauerhafte
  Fahrzeugplätze, reale Fahrzeuge und die Zuordnung beim Anstecken.
- Der Wallbox-Provider übernimmt Gerätekommunikation und die technische Umsetzung
  des Wattbudgets in Strom, Phasen und Freigabe.
- Data Insight speichert Fahrzeuge, Zuordnungen und Ladehistorie langfristig.
- RFID dient der externen Zuordnung. Die go-e soll dafür keine eigene
  RFID-Zugangsbeschränkung benötigen; diese Eigenschaft ist noch zu prüfen.
- Je Ladepunkt sind Laden für bekannte Fahrzeuge und ein freier Modus für Gäste vorgesehen.
  [Fahrzeugplätze, Helfer und Ladehistorie](docs/datenmodell.md).

HEMS bleibt alternativ direkt mit dem Wallbox-Provider oder einer eigenen
HA-Automation nutzbar. Pro physischem Anschluss gibt es genau einen Befehlsgeber.

[Umsetzungsplan](docs/umsetzungsplan.md) · [Offene Entscheidungen](docs/offene-punkte.md) ·
[Verträge](contract/README.md) · [Projektregeln](AGENTS.md)
