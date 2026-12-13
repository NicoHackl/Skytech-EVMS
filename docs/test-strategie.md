# Teststrategie

`bash scripts/check.sh` legt `.venv/` an und führt Linting, Tests und die Vertragsprüfung nach der
Tabelle „Befehle“ in `AGENTS.md` aus — genau so prüft auch Skytech X.
`python3 scripts/check_contracts.py` prüft die Vertragskopien im gemeinsamen Arbeitsordner.
`pytest -q` prüft das Add-on: lokale Ablage (Pflichtfelder, Revisionen, RFID-Kennung bleibt
lokal, 1:1-Platzzuordnung, Postausgang mit Warnung nach 25 und Verdichtung nach 30 Tagen,
unlesbare Datei sperrt Schreiben), Abgleich mit Data Insight (Reihenfolge, Ablehnung,
Abbruch, Verbindungsfehler), HTTP-Schnittstelle und mit `EVMS_INSIGHT_TEST_DSN` den
Abgleich gegen eine von Data Insight migrierte Datenbank (auch Vorgänge mit Revisionen).
`tests/test_charging.py` prüft die Ladevermittlung gegen einen simulierten Provider und ein
simuliertes HEMS: Gast im freien Modus, Budget nur mit Lebenszeichen, Weg und Zuordnung,
Rückmeldezähler, RFID im Fenster vor dem Anstecken, späte Erkennung, zweite Karte als Hinweis,
unbekannte Karte wird ignoriert, Fahrzeugkennung vor RFID, dieselbe Karte an zwei Ladepunkten, Fahrzeug ohne Platz als Gast, Ersatzwerte ohne Ersatz der Freigabe, Wiederanlauf mit und ohne gleiche
Provider-Zuordnung, Umordnung. `tests/test_ha_link.py` prüft Veröffentlichung und
Lebenszeichen gegen ein simuliertes Home Assistant. Softwaretests des HEMS liegen im
HEMS-Repository.

## Vor Hardware

- Alle drei HEMS-Wege: ausschließlich Watt; normale Verbraucher bleiben unverändert.
- Fehlende, ungültige und veraltete Rückmeldungen stoppen auch unter Zwang.
- Neustart und Zuordnungswechsel entwerten alte Budgets.
- Dynamische Grenzen gelten auch bei Rampen und Totband.
- Schreibfehler und Notabschaltung veröffentlichen kein positives Budget.
- Noch offen: konkurrierende Scans an zwei Anschlüssen, Monats-/Jahresgrenzen und
  Zeitumstellung mit synthetischen Messwerten.

## Abnahmebeispiele für den geplanten V1-Betrieb

| Ausgangslage | Erwartetes Ergebnis |
|---|---|
| Technisches Minimum am Ladepunkt 1,4 kW, am Auto 2,3 kW, Profilwechsel zwischen Ladepunkt und Fahrzeug. | Startschwelle in beiden Profilen 2,3 kW, für einen Gast 1,4 kW. Liegt das wirksame Maximum darunter, bleibt die Vorgabe bei 0 W. |
| Technische Obergrenzen 11 kW am Ladepunkt und 8 kW am Auto. | Wirksames Maximum 8 kW in beiden Profilen, sofern auch die Provider-Rückmeldung dies zulässt. `evms_fahrzeug1_max_technisch_w` ungültig ohne Ersatz: 0 W. |
| Soll wechselt von 0 W auf positive Ladeleistung, danach ändert sich das aktive Profil. | Die laufende Mindestlaufzeit bleibt an den Ladepunkt gebunden. Beim regulären Stopp beginnt die Mindestauszeit. |
| Pause wegen fehlendem PV-Überschuss, Mindestauszeit läuft. | „Überschuss“ wartet. Beim Umschalten auf „Schnell“ darf HEMS bei gültiger Freigabe und Rückmeldung bereits starten. |
| „Schnell“ bei 13 kW verfügbarem Überschuss, 11 kW Soll und 7 kW Ist. | 2 kW stehen anderen Überschussverbrauchern zur Verfügung. Der Prioritätshelfer behält seinen Wert. Bei nur 3 kW verfügbarem Überschuss ist Netzbezug für den Fehlbetrag zulässig. |
| Fahrzeugprofil aktiv, `evms_fahrzeug1_prioritat` fehlt, kein EVMS-Ersatzwert. | EVMS meldet das Fahrzeugprofil ungültig, HEMS gibt 0 W vor. Mit Ersatzwert lädt das Fahrzeug nach Plan. |
| Ladepunktprofil aktiv, Ladepunktfreigabe an, Freigabe des zugeordneten Fahrzeugplatzes aus. | 0 W. Ein Gast am selben Ladepunkt lädt nur mit der Ladepunktfreigabe. |
| Freier Modus, Gast lädt 20 min mit 3 kWh, dann Scan der Karte von `fahrzeug1`. | Neue `zuordnung_id`, kurzer Stopp, danach Plan von `fahrzeug1`. Der ganze Vorgang zählt zu `fahrzeug1`, die Gastzulassung bis zum Scan bleibt sichtbar. |
| Scan 90 s vor dem Anstecken, ein weiterer 5 min vorher. | Der erste zählt, der zweite nicht. |
| Vorgang `fahrzeug1` zugeordnet, Scan der Karte von `fahrzeug2`. | Zuordnung bleibt, Hinweis im EVMS, kein Budgetwechsel. |
| Abschnitt: 6 kWh PV, Haus 2 kWh, Wallbox A (Priorität 1) und B (Priorität 2) je 3 kWh. | A 3 kWh PV; B 1 kWh PV, 2 kWh Netz. Kosten dynamisch und Festpreis getrennt; fehlt der Slotpreis, bleibt „dynamisch“ leer. |
| Wallbox A und B beide Priorität 1, A steht in der HEMS-Geräteliste oben, PV-Rest 3 kWh, beide laden 3 kWh. | A 3 kWh PV, B 3 kWh Netz; keine Aufteilung. |
| Wallbox A auf „Schnell“ mit Priorität 5, Speicher Ladepriorität 1, PV-Rest 4 kWh, A lädt 3 kWh, Speicher 2 kWh. | Rang A 1, Speicher 2: A 3 kWh PV, Speicher 1 kWh PV. Fehlt der Rang, ist die Herkunft im Abschnitt nicht bestimmbar. |
| Arbeitspreis ab 01.01.2027 geändert. | Kosten bis 31.12.2026 bleiben unverändert. |
| Data Insight 3 Tage nicht erreichbar. | EVMS lädt weiter, puffert und überträgt danach ohne Doppelzählung. Nahe 30 Tagen Warnung, danach Verdichtung zu Tagessummen. |
| Alte positive Vorgabe nach Abstecken, Neustart oder Fahrzeugwechsel. | Erst die neue gültige Zuordnung samt frischer Rückmeldung und passender HEMS-Bestätigung erlaubt eine positive Ausgabe. |
| Eine Gastkennung an zwei Anschlüssen, ein weiterer Gast ohne Kennung und anschließende Rückzuordnung. | Anzahl der Vorgänge und Gesamtenergie stimmen vor und nach der Zuordnung. Prüfsummen im [Datenmodell](datenmodell.md). |
| Laufende Ladung mit 3 kW auf „Überschuss“, Wechsel auf „Schnell“ bei 8 kW wirksamem Maximum. | Im nächsten Zyklus 8 kW Soll ohne Hochregelzeit und Schrittweite. |
| 8 kW auf „Schnell“, Rückwechsel auf „Überschuss“ bei 2 kW Überschuss, Mindestlaufzeit läuft noch. | Im nächsten Zyklus 2 kW bei 1,4 kW Startschwelle. Bei 2,3 kW Startschwelle 0 W, und die Mindestauszeit beginnt. Andere Verbraucher erhalten nur den Rest neben dem vorgegebenen Soll. |

## Nach Lieferung der go-e

Modell, Firmware, Fahrzeug und Testdatum protokollieren. Offener Zugang,
angelernter/unbekannter Chip, wiederholter gleicher Chip, Scan vor/nach Anstecken,
Scan während des Ladens, Wallbox-/HA-/EVMS-Neustart und Netzunterbrechung prüfen.
Ein Scan darf die vom HEMS/EVMS angeforderte Ladung nicht eigenständig ändern.
Strom, Phasen, Istleistung und Zähler gegen Gerät/Referenzmessung prüfen.

Abnahme jedes Steuerungswegs einschließlich Ausfällen. Erst danach den Status
„Hardware offen“ im jeweiligen Vertrag ändern und die gemeinsame Migration freigeben.
