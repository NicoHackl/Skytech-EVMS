# AGENTS.md — Skytech EVMS

## Zweck und aktueller Umfang

Electric Vehicle Management System als geplantes Home-Assistant-Add-on:
Fahrzeuge, RFID-Zuordnung, Vermittlung von Wattbudgets zu physischen Ladepunkten,
Ladehistorie und Auswertungen mit Data Insight.

Seit 08.12.2026 enthält das Repository das Add-on in Version 0.3.0 (P5a, P5b): Fahrzeuge,
Merkmale und Plätze im Ingress, Ladevermittlung mit `sensor.evms_schnittstelle`, Ladevorgänge
und Übertragung nach Data Insight. Ohne Hardwarefreigabe. Produkt-Icon `evstation` (Panel `mdi:ev-station`). Den Umsetzungsstand
in [docs/umsetzungsplan.md](docs/umsetzungsplan.md) vor jeder Erweiterung lesen.

<!-- vorlage:basis:start -->
> Abschnitte zwischen `<!-- vorlage:…:start -->` und `<!-- vorlage:…:end -->` stammen aus der
> Vorlage (Git-Template) und werden per Vorlagen-Abgleich gepflegt. Allgemeine Änderungen daran gehören
> in die Vorlage, nicht nur in dieses Repo. Alles außerhalb gehört dem Repo. Siehe `.skytech/vorlage.json`.

## Präzedenz bei Widersprüchen

1. **Direkte Anweisung des Users im Gespräch** — schlägt alles.
2. **Diese Datei (`AGENTS.md`)** — die eisernen Regeln.
3. **`docs/`** — ausführliche technische Referenz.

Wenn `docs/` dieser Datei widerspricht, ist `docs/` falsch und wird korrigiert — nicht umgekehrt.

## Eiserne Regeln (nicht verhandelbar)

1. **Git:** Commit und Push erfolgen ausschließlich im Arbeitsbranch `dev/dev` — nie
   direkt auf `dev/main` oder `main`. Existiert der Branch weder lokal noch remote, wird er beim
   ersten Arbeitspaket neu angelegt, nicht auf einen anderen Branch ausgewichen. Nach jeder
   abgeschlossenen Aufgabe wird committet und gepusht. Danach prüft Skytech X den Stand mit allen
   Tests und schiebt ihn bei Grün selbst nach `dev/main`. Nach `main` kommt ein Stand nur durch den
   Repo-Besitzer (Knopf in Skytech X oder Merge auf GitHub) — nie durch einen Agenten. Details:
   docs/git-workflow.md.
2. **Sprache Code:** Variablen, Funktionen, Klassen, Dateinamen **englisch**.
3. **Sprache Text:** Kommentare, Commit-Messages, Log-Meldungen, UI-Texte, Labels und
   User-Hinweise **deutsch**.
4. **Changelog-Pflicht:** Jede funktionale oder gestalterische Änderung bekommt im selben
   Arbeitspaket einen Eintrag in [CHANGELOG.md](CHANGELOG.md).
5. **Doku-Pflicht:** Ändert sich Verhalten, das in `docs/` beschrieben ist, wird die betroffene
   `docs/`-Datei im selben Arbeitspaket mitgeändert. Keine Nachreichung.
6. **Keine Secrets:** Keine API-Keys, Tokens oder Zugangsdaten im Code, in Logs, in Pfaden oder in
   Commit-Messages. Ausschließlich über Umgebungsvariablen, siehe
   docs/konfiguration.md.
7. **Nicht raten:** Ist eine Anforderung unklar, wird gefragt statt geraten. Getroffene Annahmen
   werden explizit genannt.
8. **Oberfläche:** Web-Oberflächen folgen dem festgelegten Stack und Design-System — React +
   TypeScript (`strict`) + Vite, `tokens.css` + `components.css` als **unveränderte** Kopien der
   Vorlage, projekteigene Klassen ausschließlich in `app.css` und nur mit Tokens, eigenes Icon-Set.
   **Keine** UI-Bibliothek, kein CSS-Framework, kein State- oder Data-Fetching-Paket, keine
   Literalfarben und keine gestaltenden Inline-Styles. In der Seitenleiste stehen Einstellungen
   links unten; ausschließlich deren Unterseiten öffnen sich am Desktop darüber und im mobilen
   „Mehr“-Dialog darunter. Der ganze Eintrag ist anklickbar und trägt keinen Aufklapppfeil.
   Er führt zur ersten Einstellungsseite; der Zweig ist ausschließlich auf Einstellungsrouten geöffnet.
   Jede Web-Seitenleiste zeigt oben und unten den Produktnamen mit Markenmarkierung, auch ohne
   Einstellungsziele. Oben steht eine Kurzbeschreibung (1–3 Wörter), unten nur bei tatsächlicher
   Funktion ein Zusatztext; Links entstehen ausschließlich für vorhandene Ziele.
   Vor der ersten Zeile Frontend-Code
   docs/frontend.md, docs/design-system.md und
   docs/nutzertexte.md lesen.
9. **Datum und Uhrzeit:** Datumsangaben ausnahmslos als `TT.MM.JJJJ` (z. B. `13.08.2026`).
   Uhrzeiten ausnahmslos in Berliner Zeit (`Europe/Berlin`, Sommer- wie Winterzeit) als `hh:mm`,
   bei Bedarf auf die Sekunde genau als `hh:mm:ss`. **Nie** ein Zeitzonen-Kürzel oder einen Offset
   anhängen — weder als Zeichen noch als Wort: kein `+02:00`, kein `Z`, kein `MESZ`, kein `UTC`,
   und ebenso wenig „Berliner Zeit", „Ortszeit" oder `(Europe/Berlin)` als Zusatz. Die Zeitzone ist
   eine **Umrechnungsvorschrift, kein Anzeigetext**; der Leser sieht `21:03`. Gilt für alle für
   Menschen lesbaren Ausgaben: Doku, `CHANGELOG.md`, ADRs, Commit-Messages, Log-Meldungen,
   UI-Texte und Fehlermeldungen. Maschinenformate (Datenbankspalten, API-Nutzlasten, Dateinamen)
   dürfen intern abweichen; bei der Ausgabe an den User wird nach Berliner Zeit in dieses Format
   umgesetzt. Wie viel davon überhaupt angezeigt wird, regelt Regel 12 und
   docs/nutzertexte.md.
10. **Designsprache:** Es gibt fünf festgelegte, **einen Default gibt es nicht**, und geraten wird
    nie:
    - **FCR** (`data-design="fcr"`) — Vereinsfarben des FC Ruderting — für Aufgaben und Projekte
      mit Bezug zum **FC Ruderting**.
    - **Home Assistant** (`data-design="ha"`) — Weiß bzw. Schwarz je nach Hell-/Dunkel-Modus,
      Akzentfarbe **`#18BCF2`** an Stelle des Rots — für Aufgaben und Projekte mit Bezug zu
      **Home Assistant**.
    - **Skytech** (`data-design="skytech"`) — Markenblau `#007ACC` (hell) / `#3AA0E8` (dunkel) —
      für Web-Oberflächen der **Skytech**-Projekte.
    - **Skytech-X** (`data-design="skytech-x"`) — Blau des X-Zeichens `#18BCF2` mit Orange
      `#F24E18` als einzelner Kontrastfarbe, grauer Grund wie die übrigen Sprachen, dazu die Form
      der Oberfläche von Skytech X — für Web-Oberflächen, die wie **Skytech X** aussehen
      sollen, wenn der User das so festlegt.
    - **Skytech iOS** (`skytech-ios`) — dieselbe Markenfarbe als natives SwiftUI-Theme, ohne
      `data-design` — für **iOS-Apps** der Skytech-Projekte.

    Für **jedes andere Projekt** und immer dann, wenn die Zuordnung nicht zweifelsfrei ist, wird
    die Farbwahl **erfragt, bevor die erste Zeile Oberfläche entsteht**. Die Frage entfällt nur,
    wenn der User die Designsprache bereits genannt hat — dann gilt ohne Rückfrage genau diese.
    Verlangt er ausdrücklich eine Rückfrage, wird **immer** gefragt, auch wenn die Zuordnung
    offensichtlich scheint. Fehlt `data-design`, bleibt der Akzent grau: eine Oberfläche ohne
    entschiedene Designsprache soll unfertig aussehen, nicht nach einem fremden Projekt.
    Für dieses Projekt gilt: **Home Assistant (`data-design="ha"`, Akzent `#18BCF2`)**.
    Details: docs/design-system.md.
11. **Hell und Dunkel:** Jede Oberfläche bietet einen sichtbaren Schalter zwischen Hell- und
    Dunkel-Modus. Beide Modi sind vollständig ausgestaltet — kein Modus ist ein nachträglich
    invertierter Notbehelf. Die Wahl bleibt über Neuladen hinweg erhalten, die Voreinstellung
    kommt vom Betriebssystem.
12. **Nur zeigen, was den Nutzer betrifft:** Eine Vorgabe an die Umsetzung ist **kein
    Anzeigetext**. Was der Nutzer sieht, beantwortet eine Frage, die er hat — alles andere gehört
    ins Log. Nie sichtbar sind deshalb: Zeitzonen und Offsets (Regel 9), HTTP-Statuscodes,
    Ausnahme- und Klassennamen, Stacktraces, Dateipfade, SQL, technische IDs, interne
    Zustands- und Feldnamen, Werkzeug- und Framework-Namen, `null`/`undefined`/`NaN` sowie
    Genauigkeit, die die Daten nicht hergeben. Prüffrage vor jeder Angabe: *Kann der Nutzer
    deswegen etwas anderes tun?* Nein → weglassen. Maßstab ist das **Publikum**: Was der
    Endnutzer liest, bleibt frei von Technik; was der Betreiber liest (Startabbruch,
    Konfigurationsfehler, Admin-CLI), nennt Pfad und Variablenname weiterhin — er soll es
    reparieren. Muss Technisches in einer Oberfläche doch erreichbar sein (Support,
    Administration), steht es aufgeklappt oder auf einer eigenen Seite, nie in der Hauptzeile.
    Details und Beispiele: docs/nutzertexte.md.
13. **Keine KI-Accounts als Contributor:** Weder Commits noch Pull Requests tragen einen
    `Co-Authored-By`-Trailer, ein „Generated with"-Zeichen oder sonst eine Namensnennung von
    Claude, Codex, Gemini, Copilot oder einem anderen KI-Account. Auch Git-Autor und -Committer
    sind der Mensch hinter dem Repo: `NicoHackl <113907470+NicoHackl@users.noreply.github.com>`. Eine Voreinstellung des Werkzeugs, die eine solche Zeile
    anhängt, wird überstimmt.
14. **Lizenz und Unterstützung:** Jedes Repo hat eine `LICENSE` (MIT, Standard dieser Vorlage) im
    Wurzelverzeichnis, und die `README.md` nennt sie im Abschnitt „Lizenz". Dieselbe `README.md`
    verlinkt im Abschnitt „Unterstützen" den BuyMeACoffee-Link. Fehlt eines von beidem, ist das
    Repo nicht fertig eingerichtet.
15. **Lokal = Skytech X:** Die Befehle in der Tabelle „Befehle" sind die **einzige** Definition der
    Prüfung. Skytech X führt genau diese Befehle aus — keine zweite, abweichende Befehlsliste in
    `.github/workflows/`. Vor jedem Push läuft die **vollständige** Prüfung lokal, nicht nur der
    gerade betroffene Test. Eine rote Prüfung nach dem Push hat Vorrang vor jeder neuen Aufgabe
    und wird in der Reihenfolge behoben: Ursache finden, **lokal nachstellen**, beheben, erneut
    pushen. Details: [docs/test-strategie.md](docs/test-strategie.md).
16. **Projektübergreifende Verträge:** Hat das Projekt eine Schnittstelle zu einem anderen Repo,
    steht sie in `contract/contract_<master-besitzer>_<gegenstelle>/` mit einem Index in
    `contract/README.md`. Der Besitzer des Masters (bei HTTP-Schnittstellen die OpenAPI-Datei) steht
    im Namen vorn und wird zuerst geändert; die Kopie in der Gegenstelle liegt unter demselben
    relativen Pfad, bleibt **wortgleich** und wird im **selben Arbeitspaket** nachgezogen. Änderungen
    innerhalb einer Version bleiben additiv. Projekte ohne solche Schnittstelle führen keinen
    `contract/`-Ordner.
<!-- vorlage:basis:end -->

## Regeln

- Direkte Nutzeranweisungen haben Vorrang. Unklare Anforderungen erfragen und in
  [docs/offene-punkte.md](docs/offene-punkte.md) festhalten; keine offenen Entscheidungen still festlegen.
- Codebezeichner und Dateinamen für Code englisch; Doku, Kommentare, UI und Commits deutsch.
- Der freigegebene Branch heißt hier `agent/main`: Wo die Basisregeln `main` nennen, ist er gemeint.
  Arbeitsbranch ist `dev/dev`; nie direkt nach `agent/main` committen oder mergen.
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

<!-- vorlage:profil:home-assistant:start -->
### Profil home-assistant

- Für Oberflächen mit Home-Assistant-Bezug gilt die ausdrücklich gewählte Home-Assistant-Designsprache mit Markenakzent #18BCF2. Eine andere Projektzuordnung wird nicht geraten.
- Integration, Add-on und Frontendkarte sind unterschiedliche Produktarten. Den vorhandenen jeweils eigenen Versions-/Veröffentlichungsweg verwenden; neue Store- oder Releaseaktionen nicht aus einem Regelprofil ableiten.
<!-- vorlage:profil:home-assistant:end -->

<!-- vorlage:profil:python:start -->
### Profil python

- Python-Version, Abhängigkeiten und Prüfbefehle kommen aus der gebundenen Projektkonfiguration. Bestehende virtuelle Umgebung und festgelegten Prüfeinstieg verwenden; keine Paketinstallation aus Regeltexten ausführen.
- Fehlerfälle und beobachtbare Zustandsübergänge mit den vorhandenen Testwerkzeugen prüfen; echte Anbieter-/Betriebsaufrufe von synthetischen Tests unterscheiden.
- Ein Installationsbefehl mit eigenem venv legt die Umgebung mit --clear neu an (python3.12 -m venv --clear .venv && .venv/bin/pip install …). Ohne --clear scheitert er, wenn .venv aus einem früheren Lauf einem anderen Benutzer gehört, etwa nach einer lokalen Prüfung durch einen Agenten und der anschließenden Prüfung durch Skytech X.
<!-- vorlage:profil:python:end -->

<!-- vorlage:profil:web:start -->
### Profil web

- Die festgelegten Webtechnologien und das vorhandene Design-System weiterverwenden. Fachlogik und Berechtigungsentscheidungen bleiben bei der zuständigen Backendgrenze.
- Echte Interaktionsregressionen verwenden, wenn Zustand oder Bedienverhalten betroffen sind. Statische Komponentenprüfungen nicht als Browserabnahme ausgeben.
- Testskripte finden Testdateien per Muster, etwa vitest oder node --test ohne Dateiliste. Führt ein Skript Testdateien einzeln auf, gleicht ein eigener Test jede Testdatei des Projekts mit dem Skript ab und schlägt bei fehlenden Einträgen fehl. So bleibt keine neue oder vergessene Testdatei unbemerkt außen vor.
- Hell-/Dunkelmodus, schmale Darstellung, Tastaturbedienung sowie Lade-/Fehler-/Leerzustände berücksichtigen. Fremde Inhalte nur über sichere Textdarstellung ausgeben.
<!-- vorlage:profil:web:end -->

## Befehle

| Zweck | Befehl |
|---|---|
| Abhängigkeiten installieren | `python3.12 -m venv --clear .venv && .venv/bin/pip install -q --only-binary=:all: -r requirements-dev.txt -r app/requirements.txt` |
| Tests | `.venv/bin/pytest -q` |
| Linting / Formatierung | `.venv/bin/ruff check app tests` |
| Build | `cd web && npm install && npm run build` (schreibt das Bundle nach `app/static/`) |

Vor jedem Commit läuft `bash scripts/check.sh` fehlerfrei durch. Der Einstieg liest Installation,
Linting und Tests aus dieser Tabelle; Skytech X prüft das Repo mit genau diesem Befehl. Python-Pakete
landen ausschließlich in `.venv/`, nie systemweit; das Frontend (Build) gehört nicht zur Prüfung.
`scripts/check_contracts.py` vergleicht die Vertragskopien mit den Nachbar-Repos im gemeinsamen
Arbeitsordner und braucht sie daher neben diesem Repo. Deshalb gehört sie nicht zu `scripts/check.sh`
(Skytech X prüft jedes Repo einzeln); vor Vertragsänderungen von Hand mit `python3 scripts/check_contracts.py` ausführen.

<!-- vorlage:basis:pruefung:start -->
### Prüfung durch Skytech X

Skytech X prüft jedes Repo mit genau einem Befehl: `bash scripts/check.sh` — diese Norm gilt
für alle Projekte, eigene Prüfskripte daneben werden nicht aufgerufen.

- **Umgebung:** abgeschotteter Benutzer `_skytechcheck`, `CI=1`, eigenes `HOME`,
  `PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin`, Netzzugriff ja,
  **keine Geheimnisse**. Tests, die Zugangsdaten brauchen, überspringen sich ohne sie.
- **Zeitlimit:** 30 Minuten für Installation, Linting und Tests zusammen.
- **Befehle nur in der Tabelle oben pflegen** — nicht im Skript, nicht in der Prüfung selbst.
- **Nie systemweit installieren:** Python mit uv
  (`UV_PYTHON_DOWNLOADS=never uv sync --frozen --python 3.13`, danach `uv run --frozen …`) oder mit
  eigenem venv (`python3.12 -m venv --clear .venv && .venv/bin/pip install …`; `--clear`, weil
  eine `.venv` aus einem früheren Lauf einem anderen Benutzer gehören kann). `.venv/` steht in
  `.gitignore`. Den Interpreter liefert die Prüfumgebung; geladen wird keiner.
<!-- vorlage:basis:pruefung:end -->

## Einstieg

[Dokumentation](docs/README.md) · [Verträge](contract/README.md)
