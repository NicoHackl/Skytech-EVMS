# AGENTS.md — Skytech EVMS

## Zweck und aktueller Umfang

Electric Vehicle Management System als geplantes Home-Assistant-Add-on:
Fahrzeuge, RFID-Zuordnung, Vermittlung von Wattbudgets zu physischen Ladepunkten,
Ladehistorie und Auswertungen mit Data Insight.

Seit 08.12.2026 enthält das Repository das Add-on in Version 0.2.0 (P5a, P5b): Fahrzeuge,
Merkmale und Plätze im Ingress, Ladevermittlung mit `sensor.evms_schnittstelle`, Ladevorgänge
und Übertragung nach Data Insight. Ohne Hardwarefreigabe. Produkt-Icon `evstation` (Panel `mdi:ev-station`). Den Umsetzungsstand
in [docs/umsetzungsplan.md](docs/umsetzungsplan.md) vor jeder Erweiterung lesen.

## Regeln

- Direkte Nutzeranweisungen haben Vorrang. Unklare Anforderungen erfragen und in
  [docs/offene-punkte.md](docs/offene-punkte.md) festhalten; keine offenen Entscheidungen still festlegen.
- Codebezeichner und Dateinamen für Code englisch; Doku, Kommentare, UI und Commits deutsch.
- Arbeitsbranch `agent/main`; nie direkt nach `main` committen oder mergen.
  Abgeschlossene Arbeitspakete committen und auf den eingerichteten Remote pushen.
  Noch nicht festgelegte Remote-Sichtbarkeit vor der Veröffentlichung klären.
- Deutsche Conventional Commits. Änderungen im selben Arbeitspaket dokumentieren.
- Verträge unter `contract/contract_<projektpaar>/` in beiden beteiligten Repos
  wortgleich führen. Status je Seite: implementiert, Entwurf oder Hardware offen.
- Genau eine HA-Schnittstellen-Entität je Einheit; Langzeitdaten nach Data Insight.
- Keine Zugangsdaten in Dateien, Logs oder HA-Entitäten. RFID-Kennungen nicht unnötig loggen.
- Menschliche Datumsangaben `TT.MM.JJJJ`, Uhrzeiten `hh:mm[:ss]`, Umrechnung nach
  `Europe/Berlin`, ohne angehängte Zeitzonenangabe. Maschinenformate dürfen abweichen.
- Geplanter Stack: Python mit aiohttp; React + TypeScript strict + Vite für Ingress.
  Vor einer UI-Implementierung Frontend- und Designregeln aus SkytechHEMS übernehmen:
  Home-Assistant-Design, sichtbarer Hell-/Dunkel-Schalter, Design-Tokens,
  keine UI-/CSS-Bibliothek oder gestaltenden Inline-Styles.
- Prüfung: `python3 scripts/check_contracts.py`, `pytest -q`, `ruff check app tests`, bei
  Arbeit an `web/` zusätzlich `npm run build`; das Bundle in `app/static/` wird mit committet.
  Vor jedem Commit müssen Tests und Linting fehlerfrei durchlaufen.

## Einstieg

[Dokumentation](docs/README.md) · [Verträge](contract/README.md)
