# Umsetzungsplan

**Gesamtstand 07.12.2026.** Der Auftrag vom 21.10.2026 sieht zuerst Planung,
Verträge und HEMS-Vorbereitung vor. Die folgenden V1-Ziele beschreiben den
angestrebten gemeinsamen Betrieb. Die Hardwareabnahme steht aus.

## Finaler Sollzustand für V1

1. Der Betreiber richtet je unabhängig steuerbarem Anschluss einen virtuellen
   HEMS-Ladepunkt ein und verknüpft ihn im EVMS mit der physischen Wallbox.
   EVMS verwaltet stabile Fahrzeugplätze wie `fahrzeug1` für Helfer und
   Dashboards sowie reale Fahrzeuge mit eigenen IDs und Erkennungsmerkmalen.
   Die 1:1-Verknüpfung gilt je Zeitraum. Beim Anstecken entsteht die Zuordnung
   für den aktuellen Vorgang. Ein geteilter Chip allein identifiziert kein Auto.
2. Am Ladepunkt sind Profilwahl (Wallbox oder Fahrzeug) und Zugang (bekannte
   Fahrzeuge oder freier Modus) getrennt einstellbar. Gäste ohne eigenes
   Fahrzeugprofil nutzen das Ladepunktprofil. Für „Überschuss“ zählt der freie
   PV-Überschuss. „Schnell“ reserviert das wirksame Soll vorrangig, lässt
   Netzbezug zu und belässt den Prioritätshelfer auf seinem eingestellten Wert.
   „Optimiert“ und gemeinsame Anschlussgrenzen liegen außerhalb dieser V1.
3. HEMS vergibt Watt, EVMS vermittelt das zuordnungsgebundene Wattbudget,
   der Provider wählt zulässigen Strom und Phasen und setzt die Gerätefreigabe.
   HEMS erhält die gemessene Leistung zurück. EVMS-Ausfall löst keinen
   automatischen Wechsel des Befehlsgebers aus. Ohne EVMS sind der direkte
   Provider-Weg und eine eigene vertragskonforme HA-Automation vorgesehen.
4. Über Data Insight kann der Betreiber die am Ladepunkt gemessene Energie je
   Zeitabschnitt und Sitzung nach realem Auto, Fahrzeugplatz, Anschluss, Auto
   und Anschluss sowie für Gäste über alle Anschlüsse auswerten. Auch Gäste ohne
   Kennung zählen mit. Spätere eindeutige Zuordnungen erhalten die Gastzulassung
   des damaligen Vorgangs und die gemessene Gesamtsumme.

[Regelung, Grenzen und Zeiten](../contract/contract_hems_evms/contract_hems_evms.md) ·
[Fahrzeugwechsel und Gastbeispiele](datenmodell.md) ·
[DB-Vertragsentwurf](../contract/contract_evms_data_insight/contract_evms_data_insight.md)

## Arbeitspakete und Stand

| Phase | Inhalt | Stand |
|---|---|---|
| P0 | Repository, Rollen, offene Entscheidungen und Vertragsentwürfe | Vorbereitet |
| P1 | HEMS: drei explizite Watt-Anbindungen, Rückmeldungen, Ausfallverhalten, Tests und Formular; Geräteklasse Wallbox | Implementiert und softwaregeprüft; Wallbox-Klasse 1a–1d umgesetzt (HEMS D-073), Zuteilungsrang und Wallbox-Energie für Data Insight |
| P2 | RFID und Watt-Ansteuerung am konkreten go-e-Modell untersuchen | Wartet auf Hardware |
| P3 | Ladeziel- und Fahrzeugmodell präzisieren | Fahrzeugmodell, V1-Pläne, Grenzen und Mindestzeiten vereinbart. Offene Bedien- und Regelfragen siehe [Entscheidungsliste](offene-punkte.md) |
| P4 | Provider: Watt-Umsetzung, Phasenwechsel, Quellenauswahl, RFID-Scan-Erkennung, Zählerstand `energie_wh`; dazu Entfernen des Ampere-Wegs in HEMS, Provider, Energy Pilot und Powerflow Card (HEMS D-074) | Entwurf, noch nicht implementiert |
| P5 | EVMS: Add-on, Ingress, Fahrzeugverwaltung, Zuordnung, Routing und Wiederanlauf | **P5a fertig 07.12.2026:** Add-on 0.1.0, Fahrzeuge, Merkmale, Plätze, lokale Ablage mit Revisionen und Postausgang, Übertragung nach Data Insight. **P5b offen** (nach P2): Provider-Kopplung, Ladevorgänge, Routing der Wattbudgets, `sensor.evms_schnittstelle`, Fahrzeughelfer, Wiederanlauf |
| P6 | Data Insight: Rolle, Migrationen, Schreibfunktionen, Leseansichten; EVMS-Puffer | **Fertig 07.12.2026** (Data Insight Migration 0008, D-029); Puffer im EVMS umgesetzt |
| P7 | Ladehistorie und Auswertungen, Monats-/Jahresgrenzen, Herkunft und Kosten | **Fertig 07.12.2026** ohne echte Vorgänge: Herkunft und Kosten (DI Migration 0007), Tagessummen je Vorgang (0008), Grafana-Dashboard „Skytech Laden“, EVMS-Seite „Ladeenergie“ je Monat. Daten entstehen erst mit P5b |
| P8 | Gemeinsame Hardwareabnahme, Migrationsanleitung und koordinierte Freigabe | Wartet auf P2–P7 |

Der direkte Ampere-Weg ist auf beiden Softwareseiten implementiert. Die
HEMS-Watt-Anbindung ist softwaregeprüft, das EVMS-Add-on (P5a) und die
EVMS-Datenbankmigration sind implementiert; der Watt-Empfänger des Providers ist Entwurf. Der Ampere-Weg
und die drei neuen Watt-Wege benötigen jeweils die passende Hardwareabnahme.

Arbeitsstände der Gegenstellen:
[HEMS-Ladepunkt](https://github.com/NicoHackl/SkytechHEMS/blob/claude/main/docs/device_classes/charging.md) ·
[Provider und Hardware](https://github.com/NicoHackl/Skytech-HEMS-Wallbox-Provider/blob/agent/main/docs/evms-plan.md) ·
[Data-Insight-Historie](https://github.com/NicoHackl/Skytech-Data-Insight/blob/agent/main/docs/roadmap.md#geplante-evms-anbindung).

## Vom Plan zur Freigabe

| Wer | Was noch zu erledigen ist | Woran der Abschluss erkennbar ist |
|---|---|---|
| Betreiber und HEMS/EVMS | Planwechsel, Profilhelfer, Sitzung und Erkennung sind entschieden (F-02, F-04, F-12 bis F-14). Auswertung und Persistenz sind entschieden (F-05, F-07, F-09). Offen ist nur noch die hardwareabhängige Provider-Strategie (F-11). | Für jedes offene Verhalten liegt ein Beispiel mit erwartetem Ergebnis vor. |
| HEMS | Eigene Wallbox-Klasse nach [Umsetzungsplan](https://github.com/NicoHackl/SkytechHEMS/blob/claude/main/erweiterungen/wallbox_klasse/plan.md) implementieren (1a Regelkern, 1b Fahrzeugwerte, 1c Oberfläche, 1d Zuteilungsrang). Bestehende Ampere-Konfigurationen und Betrieb ohne EVMS prüfen. | Sollwerte, Restbudget und aktive Quelle stimmen mit den Abnahmefällen überein. |
| Provider | Am konkreten Gerät Kennungen, Zähler, Wattstufen, Phasenwechsel und Ausfallverhalten ermitteln. Danach Felder und Quellenauswahl mit EVMS festlegen und implementieren. | Ein Anschluss akzeptiert nur seinen konfigurierten Befehlsgeber. Eine erloschene Bestätigung ermöglicht keinen Neustart. |
| EVMS | Add-on und Einrichtung, zeitliche Fahrzeugzuordnung, Gastbetrieb, frische Rückmeldungen und Wiederanlauf implementieren. | Fahrzeugwechsel invalidiert das alte Budget. Mit demselben Fahrzeugplatz bleiben Helfer und Dashboard beim Fahrzeugtausch nutzbar. |
| Data Insight und EVMS | Schema, Rechte und Übertragung konkretisieren. Migrationen, Puffer, Wiederholung, Korrekturen und Leseansichten umsetzen. | Bei Wiederholung, nach Ausfall und nach Wiederherstellung stimmen Sitzungen und Summen. |
| Alle vier Projekte | Paarverträge wortgleich abgleichen, die drei Watt-Wege einzeln testen und die Ergebnisse für Modell und Firmware dokumentieren. | Für jeden freigegebenen Weg liegen Software- und Hardwareprüfungen, bekannte Grenzen und eine Anleitung zur bewussten Migration vor. |

## Abnahme vor Freigabe

Alle drei Wege separat prüfen. Bestandsanlagen bleiben bis zur bewussten Migration
auf ihrem bisherigen Weg. Das HEMS allein macht aus dem bisherigen Ampere-Provider
keinen Watt-Empfänger. Fehlende neue Rückmeldung blockiert die neue HEMS-Anbindung.

Die HEMS-Schnittstelle zur Freigabe des neuen Budgets wird mit Mock-Gegenstellen
getestet. Das bestätigt weder die reale Phasenumschaltung noch RFID oder Energiezähler.
Jedes Projekt pflegt seinen tatsächlichen Status im jeweiligen Vertrag.
