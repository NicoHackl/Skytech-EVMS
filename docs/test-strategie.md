# Teststrategie

Aktuell prüft `python3 scripts/check_contracts.py` die Vertragskopien im gemeinsamen
Arbeitsordner. Softwaretests des HEMS liegen im HEMS-Repository.

## Vor Hardware

- Alle drei HEMS-Wege: ausschließlich Watt; normale Verbraucher bleiben unverändert.
- Fehlende, ungültige und veraltete Rückmeldungen stoppen auch unter Zwang.
- Neustart und Zuordnungswechsel entwerten alte Budgets.
- Dynamische Grenzen gelten auch bei Rampen und Totband.
- Schreibfehler und Notabschaltung veröffentlichen kein positives Budget.
- Später: EVMS-Zuordnungen, konkurrierende Scans, Puffer, Wiederholungen, DB-Ausfälle,
  Monats-/Jahresgrenzen und Zeitumstellung mit synthetischen Messwerten testen.

## Abnahmebeispiele für den geplanten V1-Betrieb

| Ausgangslage | Erwartetes Ergebnis |
|---|---|
| Technisches Minimum am Ladepunkt 1,4 kW, am Auto 2,3 kW. Das aktive Profil verlangt 4 kW, später bleibt das Feld leer. | Startschwelle zuerst 4 kW, danach 2,3 kW. Liegt das wirksame Maximum darunter, bleibt die Vorgabe bei 0 W. |
| Technische Obergrenzen 11 und 8 kW, aktives Profil auf 6 kW begrenzt. | Wirksames Maximum 6 kW, bei leerem Profilfeld 8 kW, sofern auch die Provider-Rückmeldung dies zulässt. |
| Soll wechselt von 0 W auf positive Ladeleistung, danach ändert sich das aktive Profil. | Die laufende Mindestlaufzeit bleibt an den Ladepunkt gebunden. Beim regulären Stopp beginnt die Mindestauszeit. |
| Pause wegen fehlendem PV-Überschuss, Mindestauszeit läuft. | „Überschuss“ wartet. Beim Umschalten auf „Schnell“ darf HEMS bei gültiger Freigabe und Rückmeldung bereits starten. |
| „Schnell“ bei 13 kW verfügbarem Überschuss, 11 kW Soll und 7 kW Ist. | 2 kW stehen anderen Überschussverbrauchern zur Verfügung. Der Prioritätshelfer behält seinen Wert. Bei nur 3 kW verfügbarem Überschuss ist Netzbezug für den Fehlbetrag zulässig. |
| Alte positive Vorgabe nach Abstecken, Neustart oder Fahrzeugwechsel. | Erst die neue gültige Zuordnung samt frischer Rückmeldung und passender HEMS-Bestätigung erlaubt eine positive Ausgabe. |
| Eine Gastkennung an zwei Anschlüssen, ein weiterer Gast ohne Kennung und anschließende Rückzuordnung. | Anzahl der Vorgänge und Gesamtenergie stimmen vor und nach der Zuordnung. Prüfsummen im [Datenmodell](datenmodell.md). |

Für den laufenden Wechsel von 3 auf 8 kW und den Rückwechsel wird das
erwartete Rampenverhalten nach der Betreiberentscheidung ergänzt (F-12).

## Nach Lieferung der go-e

Modell, Firmware, Fahrzeug und Testdatum protokollieren. Offener Zugang,
angelernter/unbekannter Chip, wiederholter gleicher Chip, Scan vor/nach Anstecken,
Scan während des Ladens, Wallbox-/HA-/EVMS-Neustart und Netzunterbrechung prüfen.
Ein Scan darf die vom HEMS/EVMS angeforderte Ladung nicht eigenständig ändern.
Strom, Phasen, Istleistung und Zähler gegen Gerät/Referenzmessung prüfen.

Abnahme jedes Steuerungswegs einschließlich Ausfällen. Erst danach den Status
„Hardware offen“ im jeweiligen Vertrag ändern und die gemeinsame Migration freigeben.
