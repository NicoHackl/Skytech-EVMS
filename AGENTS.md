# AGENTS.md — Skytech EVMS

## Zweck und aktueller Umfang

Electric Vehicle Management System als geplantes Home-Assistant-Add-on:
Fahrzeuge, RFID-Zuordnung, Vermittlung von Wattbudgets zu physischen Ladepunkten,
Ladehistorie und Auswertungen mit Data Insight.

Seit 08.12.2026 enthält das Repository das Add-on in Version 0.3.0 (P5a, P5b): Fahrzeuge,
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
- Prüfung: `bash scripts/check.sh` (Befehle siehe unten), bei Arbeit an `web/` zusätzlich
  `npm run build`; das Bundle in `app/static/` wird mit committet.
  Vor jedem Commit müssen Tests und Linting fehlerfrei durchlaufen.

## Befehle

| Zweck | Befehl |
|---|---|
| Abhängigkeiten installieren | `python3.12 -m venv .venv && .venv/bin/pip install -q --only-binary=:all: -r requirements-dev.txt -r app/requirements.txt` |
| Tests | `.venv/bin/pytest -q` |
| Linting / Formatierung | `.venv/bin/ruff check app tests` |
| Build | `cd web && npm install && npm run build` (schreibt das Bundle nach `app/static/`) |

Vor jedem Commit läuft `bash scripts/check.sh` fehlerfrei durch. Der Einstieg liest Installation,
Linting und Tests aus dieser Tabelle; Skytech X prüft das Repo mit genau diesem Befehl. Python-Pakete
landen ausschließlich in `.venv/`, nie systemweit; das Frontend (Build) gehört nicht zur Prüfung.
`scripts/check_contracts.py` vergleicht die Vertragskopien mit den Nachbar-Repos im gemeinsamen
Arbeitsordner und braucht sie daher neben diesem Repo. Deshalb gehört sie nicht zu `scripts/check.sh`
(Skytech X prüft jedes Repo einzeln); vor Vertragsänderungen von Hand mit `python3 scripts/check_contracts.py` ausführen.

## Einstieg

[Dokumentation](docs/README.md) · [Verträge](contract/README.md)
