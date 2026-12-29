# Changelog

## Dokumentation — 29.12.2026 (Weg nach agent/main)

- Skytech X prüft jeden Stand auf `dev/dev` und schiebt grüne nach `dev/main`; nach `agent/main` übernimmt sie nur der Repo-Besitzer. `scripts/ci-fallback.sh` entfällt. Keine Änderung am Add-on.

## Dokumentation — 14.12.2026 (Vorlage angebunden)

- Das Repo ist an die Vorlage (Git-Template) angebunden: `.skytech/vorlage.json` mit den Profilen home-assistant, python und web.
- Neu aus der Vorlage: `CLAUDE.md` und `GEMINI.md` als Verweise auf `AGENTS.md` sowie `scripts/ci-fallback.sh` (Arbeitsbranch `agent/main`).
- `AGENTS.md` enthält zusätzlich die Basisregeln, die Prüfung durch Skytech X und die Regeln der drei Profile; die bisherigen Regeln des Repos bleiben unverändert.
- Was die Basisregeln verlangen und noch fehlt, steht unter „Abweichungen zur Vorlage“ in [docs/offene-punkte.md](docs/offene-punkte.md).
- Keine Funktionsänderung am Add-on; die Version in `config.yaml` bleibt 0.3.0.

## 0.3.0 — 08.12.2026 (Erkennung und Ersteinrichtung)

- Neu: **Geführte Ersteinrichtung** auf der Seite „Fahrzeuge“. Beim Anlegen wird der nächste freie Fahrzeugplatz vorgeschlagen; eine Prüfliste zeigt, ob Erkennungsmerkmal, Platz und die Helfer in Home Assistant (oder Ersatzwerte) vorhanden sind, und liefert die Helfer als YAML zum Kopieren.
- Geändert: Ein erkanntes **Fahrzeug ohne Fahrzeugplatz lädt wie ein Gast** mit den Einstellungen des Ladepunkts, statt gesperrt zu sein; in der Historie steht der Vorgang beim Fahrzeug (Vertrag HEMS–EVMS 0.15).
- Neu: Liefert die Wallbox eine **Fahrzeugkennung**, hat sie Vorrang vor der RFID-Karte (Vertrag EVMS–Provider 0.6, Feld `<a>_fahrzeugkennung`; die go-e liefert sie voraussichtlich nicht).
- Geändert: Wird die Karte eines Fahrzeugs gelesen, das schon an einem anderen Ladepunkt lädt, gibt es nur einen Hinweis. Unbekannte Karten werden ignoriert.

## 0.2.0 — 08.12.2026 (P5b: Ladevermittlung)

- Neu: **Seite „Ladepunkte“** – HEMS-Ladepunkt mit dem Anschluss im Wallbox-Provider verknüpfen, Live-Zustand (Fahrzeug, Budget, Ladeleistung, Sperrgrund) und die letzten Ladevorgänge; ein Vorgang lässt sich mit Grund einem anderen Fahrzeug zuordnen.
- Neu: **Ladevermittlung.** Das EVMS veröffentlicht `sensor.evms_schnittstelle`: Rückmeldung je HEMS-Ladepunkt nach Watt-Ladeprotokoll 1 mit Zuordnungsart und Fahrzeugwerten, Budget je Anschluss für den Provider und ein Lebenszeichen. Das Budget kommt aus dem HEMS-Helfer und wird nie erhöht.
- Neu: **Fahrzeugerkennung per RFID** (Karte bis 2 Minuten vor dem Anstecken, einstellbar mit `rfid_fenster_s`), Zulassung nach dem Zugang des Ladepunkts, Gastladung im freien Modus, späte Erkennung eines Gasts, Hinweis bei einer zweiten Karte. Unbekannte Karten werden ignoriert.
- Neu: **Ersatzwerte je Fahrzeugplatz** (Ladeplan, Priorität, technisches Minimum und Maximum), wenn ein Helfer `input_*.evms_<platz>_*` fehlt. Die Freigabe hat nie einen Ersatz.
- Neu: **Ladevorgänge** gehen als Revisionen nach Data Insight; nach einem Neustart wird ein laufender Vorgang mit gleichem Steckvorgang fortgesetzt, das Budget beginnt neu.
- Verträge: HEMS–EVMS 0.14, EVMS–Provider 0.5, EVMS–Data Insight 0.8 und Watt-Ladeprotokoll 1 melden das EVMS als implementiert.

## Dokumentation — 08.12.2026 (kein Zwischenstopp)

- Watt-Ladeprotokoll 1, Pflicht 4: Empfänger mit eigenem Helfer nehmen den Betrag aus dem Helfer; `ladeziele` bestätigt Weg und Zuordnung. Kein kurzer Stopp mehr, wenn das HEMS das Budget ändert (wie beim Battery-Provider).
- Vertrag EVMS-Provider 0.5: Der Provider übernimmt das EVMS-Budget ohne Abgleich mit dem HEMS-Betrag. Das EVMS nimmt den Betrag aus dem HEMS-Helfer und darf ihn nur kürzen.

## Dokumentation — 07.12.2026 (Ampere-Weg entfernt, P5b-Entscheidungen)

- Watt-Ladeprotokoll: Den Ampere-Weg gibt es nicht mehr (HEMS D-074, Provider D-009); Plan P4 in Software fertig.
- Entscheidungen für P5b festgehalten: Seite „Ladepunkte“, Fahrzeugplatz-Helfer mit EVMS-Ersatzwerten, Fortsetzen des Vorgangs nach Neustart.

## Dokumentation — 07.12.2026 (Provider-Empfänger)

- Vertrag EVMS-Provider 0.4 und Watt-Ladeprotokoll 1: Der Provider nimmt EVMS-Budgets aus `anschluesse` an (Befehlsweg „Skytech EVMS“, Provider D-008), prüft die HEMS-Deckung und meldet nach Protokoll 1 zurück; RFID-Scan noch leer.

## Dokumentation — 07.12.2026 (Feldschema Provider)

- Vertrag EVMS-Provider 0.4: Feldschema nach Watt-Ladeprotokoll 1 mit EVMS als Befehlsgeber, Anschluss-Präfix, Budget in `anschluesse`, RFID-Scan-Feld und Standardwerte der Umrechnung Watt → Strom/Phasen.

## Dokumentation — 07.12.2026 (Kennzeichen aus dem HEMS)

- Vertrag EVMS-Data-Insight: Ob eine Wallbox im Hausverbrauch steckt, meldet jetzt das HEMS je Gerät; die Einstellung in Data Insight entfällt.

## 0.1.0 — 07.12.2026 (P5a)

- Erstes installierbares Add-on „Skytech EVMS“ mit Ingress (Panel „EVMS“, Icon Ladestation): Fahrzeuge (Name, Kennzeichen, Batteriekapazität, Hersteller und Modell, Icon, Farbe, archivieren), Erkennungsmerkmale (RFID-Chip, Fahrzeugkennung; die Kennung bleibt im Add-on) und Fahrzeugplätze mit Verlauf.
- Übertragung nach Data Insight über den neuen Zugang `skytech_evms`; ein Postausgang hält Änderungen bei Ausfall bis zu 30 Tage, warnt ab 25 Tagen und verdichtet danach auf den neuesten Stand.
- Übersicht mit Verbindungsstand und den HEMS-Ladepunkten mit Anbindung „Über EVMS“.
- Seite „Ladeenergie“: Monatsauswertung je Fahrzeug, Ladepunkt, Fahrzeugplatz und Gastkennung mit Herkunft (PV, Speicher, Netz) und Kosten (dynamisch, Festpreis) aus Data Insight.
- Noch nicht enthalten: Provider-Kopplung, Ladevorgänge, Wattbudgets, `sensor.evms_schnittstelle` (P5b, nach der Hardware).

## Dokumentation — 07.12.2026 (Data Insight P6)

- Data Insight hat die EVMS-Anbindung umgesetzt (Rolle `skytech_evms`, Migration 0008). Vertrag EVMS-Data-Insight 0.8: Status aktualisiert.

## Dokumentation — 07.12.2026 (Datenmodell Data Insight)

- Vertrag EVMS-Data-Insight 0.8: Tabellen, Funktionen und Sichten festgelegt. Energie je Vorgang aus der HEMS-Reihe, Fahrzeugfelder, Korrekturen nur im EVMS, unbegrenzte Aufbewahrung mit Tagessummen. Keine rohe RFID-UID in Data Insight.

## Dokumentation — 07.12.2026 (Ampere veraltet)

- P4 umfasst jetzt auch das Entfernen des Ampere-Wegs in allen Gegenstellen (HEMS D-074). Annahmen der Herkunftssicht vom User bestätigt (Vertrag EVMS-Data-Insight 0.7).

## Dokumentation — 06.12.2026 (Herkunft umgesetzt)

- Wallbox-Energie für die Herkunft kommt vom HEMS (Zählerstand `<prefix>_energie_wh` im Watt-Ladeprotokoll, das EVMS reicht ihn durch); Bilanz in 15-min-Abschnitten. Vertrag EVMS-Data-Insight 0.7; Data Insight hat Sicht und Tarifliste umgesetzt. HEMS-Zuteilungsrang und Wallbox-Energie (Vertrag HEMS-Data-Insight 0.5) sind implementiert.

## Dokumentation — 06.12.2026 (HEMS-Wallbox-Klasse umgesetzt)

- HEMS hat die Geräteklasse `wallbox` mit Ladeplänen, Profilwahl und Fahrzeugwerten aus `sensor.evms_schnittstelle` umgesetzt (HEMS D-073). Vertrag HEMS-EVMS 0.13: Status aktualisiert. Watt-Ladeprotokoll: Werteliste für `grund` festgelegt.

## Dokumentation — 06.12.2026 (Feldnamen)

- Vertrag HEMS-EVMS 0.13: EVMS veröffentlicht je Präfix `zuordnung_art`, `fahrzeugplatz`, `fahrzeug_name`, `fahrzeug_ladeplan`, `fahrzeug_prioritat`. Watt-Ladeprotokoll: HEMS-Zusatzfelder der Wallbox-Klasse in `ladeziele`, darunter `zugang` für die Zulassung.

## Dokumentation — 06.12.2026 (Ampere-Umrechnung)

- F-11 um Umrechnung Watt → Strom/Phasen und Istleistung erweitert; zuständig ist der Wallbox-Provider.

## Dokumentation — 06.12.2026 (Wallbox-Klasse)

- Fahrzeuggrenzen und -freigabe über die bestehenden Protokollfelder, Vorrang des Regelmodus und Speicherdeckung bei „Schnell“ festgelegt, Zwang entfällt. Vertrag HEMS-EVMS 0.12; HEMS-Umsetzungsplan verlinkt.

## Dokumentation — 06.12.2026 (Profil und Zugang)

- Helfer `ems_<prefix>_profil` und `ems_<prefix>_zugang` am HEMS-Ladepunkt festgelegt; EVMS liest den Zugang über die HEMS-Schnittstelle. Vertrag HEMS-EVMS 0.11.

## Dokumentation — 06.12.2026 (technische Grenzen)

- Min/Max-Helfer als technische Grenzen wie beim Heizstab (`min_technisch_w`, `max_technisch_w`), unabhängig von der Profilwahl. Fachliche Grenzen je Profil folgen optional später. Vertrag HEMS-EVMS 0.10.

## Dokumentation — 06.12.2026 (F-16)

- Bilanzreihenfolge kommt aus dem HEMS-Zuteilungsrang; EVMS sendet keine Priorität mehr. Vertrag EVMS-Data-Insight 0.6, gemeinsam mit HEMS-Data-Insight 0.4.

## Dokumentation — 06.12.2026 (F-03, F-06, F-15)

- Reihenfolge von Speicherladung und Wallboxen, Gleichstand und Hausverbrauchseinstellung festgelegt. Anschlussauswahl, öffentliche Ladungen und Importe aus V1 genommen. Vertrag EVMS-Data-Insight 0.5, neue Frage F-16.

## Dokumentation — 06.12.2026 (F-05, F-07, F-09)

- Herkunft und Kosten der Ladeenergie, Anzeigeorte, Konfigurationsbesitz und Puffer festgelegt. Vertrag EVMS-Data-Insight 0.4. Neue Detailfrage F-15.

## Dokumentation — 06.12.2026 (F-02, F-04, F-14)

- Ladevorgang vom Anstecken bis Abstecken, Scanfenster, späte Erkennung eines Gasts und widersprüchliche Karten festgelegt. Verträge HEMS-EVMS 0.9, EVMS-Data-Insight 0.3, EVMS-Provider 0.3.

## Dokumentation — 06.12.2026 (F-13)

- Profilhelfer für Ladepunkt und Fahrzeugplatz, Zuständigkeit für Ersatzwerte, Übergabe der Fahrzeugwerte, doppelte Freigabe und Anzeige festgelegt. HEMS-EVMS-Vertrag 0.8.

## Dokumentation — 06.12.2026 (F-12)

- Planwechsel zwischen „Überschuss“ und „Schnell“ ohne Rampe festgelegt; Rückwechsel ohne Mindestlaufzeit, Sollwert zählt bei der Verteilung als belegt. HEMS-EVMS-Vertrag 0.7.

## Dokumentation — 06.12.2026

- Gesamtplan für V1 mit Entscheidungsstand, Zuständigkeiten und Abnahmefällen aktualisiert. Der DB-Vertragsentwurf umfasst Gastladungen und rückwirkende Zuordnungen.

## Dokumentation — 04.12.2026

- Ausnahme von der Mindestauszeit beim Wechsel von „Überschuss“ auf „Schnell“ im V1-Plan festgelegt.
- V1-Obergrenze aus technischen Grenzen und optionalem Wallbox- oder Fahrzeuglimit dokumentiert.
- Startschwelle und ladepunktgebundene Mindestzeiten für die geplante Wallbox-Klasse festgelegt.

## Dokumentation — 26.11.2026

- Fahrzeugplätze mit stabilen Helfern, wechselnde reale Fahrzeuge, Ladepunkt- oder Fahrzeugregelung und freie Gastladung dokumentiert. Die geplante Historie ordnet gemessene Energie auch rückwirkend zu.

## Unreleased — 21.10.2026

- Planungsrepository für Skytech EVMS angelegt.
- Architektur, Arbeitspakete, offene Entscheidungen und bilaterale Vertragsentwürfe vorbereitet.
- Noch keine Laufzeitsteuerung, RFID-Erkennung, Datenbankmigration oder HA-Installation.
