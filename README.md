# Skytech EVMS

**Electric Vehicle Management System** — geplantes Home-Assistant-Add-on für
Fahrzeugverwaltung, RFID-Zuordnung, Ladevermittlung und Ladeauswertungen.

**Stand 26.11.2026: Repository und Schnittstellenplanung vorbereitet. Noch kein
installierbares Add-on.** Die erste go-e-Wallbox ist noch nicht geliefert;
Gerätetyp, Firmware, RFID-Verhalten und technische Ladeumsetzung sind offen.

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
