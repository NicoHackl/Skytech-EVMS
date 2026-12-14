# Offene Punkte

**Stand: 14.12.2026. Keine offene Frage gilt als stillschweigend entschieden.**

## Bereits entschieden

- Name Skytech EVMS; eigenes HA-Add-on als Ziel.
- HEMS gibt für die neuen Wallbox-Wege Wattbudgets aus.
- Drei Wege: über EVMS, direkt zum Wallbox-Provider, eigene HA-Automation.
- Fahrzeug-ID bevorzugt, falls ein Gerät sie tatsächlich liefert; RFID als akzeptierte
  Alternative, sofern extern auswertbar ohne go-e-Zugangsbeschränkung.
- F-01: Ein virtueller HEMS-Ladepunkt je unabhängig steuerbarem Anschluss.
  EVMS verbindet ihn mit dem Provider-Anschluss. Reales Fahrzeug und virtueller
  Fahrzeugplatz sind zeitbezogen 1:1 zugeordnet.
- Ladepunkt- oder Fahrzeugwerte wählbar. Nur bekannte Fahrzeuge oder freier Modus
  mit Gastladung. Auswertung einschließlich rückwirkender Zuordnung gemäß [Datenmodell](datenmodell.md).
- F-10: Technische Maximalleistung je Wallbox. Eine gemeinsame Leistungsgrenze
  für mehrere Ladepunkte liegt außerhalb des aktuellen Umfangs.
- Für V1 sind das technische Minimum sowie die beiden
  ladepunktgebundenen Mindestzeiten einschließlich der Ausnahme beim Wechsel auf „Schnell“ festgelegt. [Startschwelle und Zeitschutz](../contract/contract_hems_evms/contract_hems_evms.md#startschwelle-und-zeitschutz-der-geplanten-wallbox-klasse-v1).
- Auch die [maximale Ladeleistung](../contract/contract_hems_evms/contract_hems_evms.md#maximale-ladeleistung-v1) ist für V1 festgelegt: kleinste technische Grenze von Ladepunkt, Fahrzeug und Rückmeldung. Fachliche Min/Max je Profil folgen optional in einer späteren Version.
- „Schnell“ reserviert nach Sollleistung, „Überschuss“ verwendet PV-Überschuss.
  „Optimiert“ mit Energie-, Reichweiten- und Zeitvorgaben sowie dynamischen
  Tarifen ist zurückgestellt (F-08). Eine spätere Einbindung des Energy Pilot bleibt offen.
- F-12: Planwechsel ohne Rampe. „Schnell“ springt auf das wirksame Maximum,
  der Rückwechsel springt ohne Mindestlaufzeit auf die Überschusszuteilung oder 0 W.
  Der vorgegebene Sollwert zählt für andere Verbraucher als belegt. [Planwechsel](../contract/contract_hems_evms/contract_hems_evms.md#ladepläne-der-geplanten-wallbox-klasse-v1).
- F-13: Helfer Ladeplan und Priorität (folgen der Profilwahl) sowie technisches
  Min/Max in W und Freigabe (gelten immer). Ladepunkthelfer gehören dem HEMS (Ersatzwerte nach HEMS D-061),
  Fahrzeugplatzhelfer dem EVMS (eigener Ersatzwert, sonst 0 W). EVMS übergibt die
  Fahrzeugwerte über `sensor.evms_schnittstelle`. Ladepunkt- und Fahrzeugfreigabe
  müssen beide aktiv sein. Keine Übersteuerung je Vorgang in V1.
  [Profilhelfer](../contract/contract_hems_evms/contract_hems_evms.md#profilhelfer-und-übergabe-v1-entwurf).
- F-04: Ladevorgang vom Anstecken bis zum Abstecken, Pausen eingeschlossen.
- F-14: Späte Erkennung eines Gasts ordnet den ganzen Vorgang dem Fahrzeug zu.
  Ab Erkennung gelten Fahrzeugprofil und neue Zuordnungskennung.
- F-02: Scan zählt ab 2 Minuten vor dem Anstecken (einstellbar, an Hardware zu
  bestätigen) bis zum Abstecken. Eine weitere bekannte Karte in einem
  zugeordneten Vorgang ergibt nur einen Hinweis; manuelle Korrektur im EVMS.
  [Ladevorgang und Erkennung](datenmodell.md#ladevorgang-und-erkennung-v1).
- F-05: Herkunft PV/Speicher/Netz und Kosten, Wallboxen nachrangig nach dem Haus,
  untereinander nach Priorität. Kosten dynamisch und mit Festpreis parallel;
  PV und Speicher zur Einspeisevergütung. Tarifliste mit Gültigkeit in Data Insight,
  Berechnung als Data-Insight-Sicht. [Herkunft und Kosten](../contract/contract_evms_data_insight/contract_evms_data_insight.md#herkunft-und-kosten-v1-data-insight-implementiert).
- F-07: Auswertungen im EVMS-Ingress, Grafana ergänzend auf denselben Sichten.
- F-09: Konfiguration führend lokal im Add-on, Kopie in Data Insight;
  Puffer 30 Tage mit Warnung, bei Überlauf Verdichtung zu Tagessummen.
- F-15: Speicherladung und Wallboxen teilen den PV-Rest nach HEMS-Priorität,
  bei Gleichstand nach Geräteliste wie in der Regelung. Einstellung in Data
  Insight, ob der Hausverbrauch die Wallboxen enthält (Voreinstellung ja).
- F-16: Reihenfolge aus der HEMS-Reihe `hems.rang_<geraet>` (Vertrag HEMS–Data
  Insight 0.4); „Schnell“ steht wie in der Regelung vorne. EVMS sendet keine Priorität.
- Energiequelle der Herkunft (06.12.2026): Die Wallbox-Energie kommt vom HEMS
  (`hems.energie_<geraet>`, Vertrag HEMS–Data Insight 0.5), nicht aus EVMS-Abschnitten.
  Das HEMS liest dafür nur den gemessenen Zählerstand `<prefix>_energie_wh` aus der
  Rückmeldung; EVMS reicht die Gesamtenergie des Providers dort durch. Bilanzabschnitt
  15 min. Heizstab und Binärgeräte folgen später über dasselbe Prinzip. F-05, F-15 und
  F-16 sind in Data Insight umgesetzt (`v_wallbox_herkunft_15min`, Tarifliste).
- Datenmodell EVMS–Data Insight (07.12.2026): Energie je Vorgang aus der HEMS-Reihe,
  EVMS sendet nur Vorgänge und Zuordnungen. Fahrzeugfelder: Name, Kennzeichen,
  Batteriekapazität, Hersteller und Modell, Icon und Farbe. Korrekturen nur im EVMS als
  Revision. Aufbewahrung unbegrenzt, Energie je Vorgang und Tag festgeschrieben.
  [Vertrag 0.8](../contract/contract_evms_data_insight/contract_evms_data_insight.md#datenmodell-und-funktionen-08-data-insight-implementiert).
- HEMS D-074 (07.12.2026): Ampere-Weg entfernt – auf Entscheidung „jetzt entfernen“ im selben
  Arbeitspaket in HEMS, Provider (D-009), Energy Pilot und Powerflow Card.
- P5b (Entscheidungen 07.12.2026): Verknüpfung Provider-Anschluss ↔ HEMS-Ladepunkt auf einer
  neuen EVMS-Seite „Ladepunkte“; die Fahrzeugplatz-Helfer `input_*.evms_fahrzeugN_*` legt der
  Betreiber an, fehlt einer, gilt ein im EVMS hinterlegter Ersatzwert je Platz (Freigabe nie
  ersetzt); nach einem EVMS-Neustart mit unveränderter Provider-Zuordnung und gestecktem
  Fahrzeug wird der Vorgang mit derselben Fahrzeugzuordnung fortgesetzt, an das HEMS geht
  eine neue EVMS-`zuordnung_id` (Budget beginnt neu). Umgesetzt 08.12.2026 (Add-on 0.2.0).
- Umsetzung P5b (08.12.2026), entschieden: Ein Fahrzeug ohne Fahrzeugplatz lädt wie ein Gast
  (Ladepunktprofil, nur Ladepunktfreigabe), die Historie führt es beim Fahrzeug; die geführte
  Ersteinrichtung auf der Seite „Fahrzeuge“ schlägt den nächsten freien Platz vor und liefert die
  Helfer als YAML. Erkennung: Fahrzeugkennung der Wallbox vor RFID; dieselbe Karte an einem
  zweiten Ladepunkt ergibt nur einen Hinweis. Eine unbekannte RFID-Karte wird ignoriert (entschieden 08.12.2026); Karten legt der
  Betreiber von Hand an. Die UID im Provider-Attribut bleibt im HA-Verlauf (entschieden 08.12.2026). Ohne gemeldeten Zugang gilt „Nur bekannte
  Fahrzeuge“. Ohne gestecktes Fahrzeug meldet EVMS keine Freigabe. Das Budget an den Provider
  ist höchstens das wirksame Maximum.
- Feldschema EVMS–Provider (07.12.2026): Watt-Ladeprotokoll 1 mit EVMS als Befehlsgeber,
  Anschluss über das Präfix im Provider, Budget in `sensor.evms_schnittstelle` → `anschluesse`.
  Umrechnung Watt → Strom/Phasen nach der HEMS-Regel als Standardwerte (Sperrzeit 300 s,
  Spannung gemessen sonst 230 V, Strom abgerundet); F-11 prüft sie nur noch an der Hardware.
  [Vertrag 0.6](../contract/contract_evms_wallbox_provider/contract_evms_wallbox_provider.md).
- F-03, F-06: Anschlussauswahl je Fahrzeug, öffentliche Ladungen und Importe
  sind nicht Teil von V1.
- Langzeitablage mit Data Insight. Der Vertragsentwurf umfasst Gastladungen.
- go-e noch nicht geliefert; Modell und Firmware sind nicht bekannt.

## Fachliche Entscheidungen vor EVMS-Implementierung

| ID | Frage | Blockiert |
|---|---|---|
| F-11 | Prüfzeiten und Start-/Stopp-/Phasenwechselstrategie passend zu Fahrzeug und Wallbox? Standardwerte festgelegt (Vertrag EVMS–Provider 0.6), Prüfung an der Hardware | Provider |

F-11 umfasst seit 06.12.2026 auch die Umrechnung Watt → Strom/Phasen und die
Ermittlung der Istleistung. Beides liegt vollständig beim Wallbox-Provider; EVMS
reicht nur Watt weiter. Teilfragen: [Provider-Plan](https://github.com/NicoHackl/Skytech-HEMS-Wallbox-Provider/blob/agent/main/docs/evms-plan.md).

## Abweichungen zur Vorlage (Stand 14.12.2026)

Seit dem 14.12.2026 ist das Repo an die Vorlage angebunden (`.skytech/vorlage.json`, Profile
home-assistant, python und web). Die übernommenen Basisregeln in `AGENTS.md` verlangen Folgendes,
das im Repo noch fehlt. Über jeden Punkt entscheidet Nico in einem eigenen Auftrag; bis dahin ist
nichts davon stillschweigend festgelegt.

- **Regel 1 (Git-Weg):** Es gibt keinen GitHub-Actions-Workflow (`.github/` fehlt) und keinen Branch
  `dev/main`. Der Weg vom Arbeitsbranch `agent/main` nach `dev/main` und `main` ist offen.
  `scripts/ci-fallback.sh` pusht nach `dev/main` und wird erst benutzt, wenn dieser Weg festgelegt ist.
- **Regel 8 (Design-System):** Die Oberfläche nutzt `web/src/styles.css` statt unveränderter Kopien
  von `tokens.css` und `components.css` aus der Vorlage mit projekteigenen Klassen in `app.css`.
- **Regel 14 (Lizenz und Unterstützung):** `LICENSE` sowie die Abschnitte „Lizenz“ und „Unterstützen“
  in `README.md` fehlen.
- **Doku-Dateien:** Die Basisregeln verweisen auf `docs/git-workflow.md`, `docs/konfiguration.md`,
  `docs/frontend.md`, `docs/design-system.md` und `docs/nutzertexte.md`. Keine davon gibt es im Repo;
  die Verweise stehen in `AGENTS.md` deshalb ohne Link.

## Hardwareabhängige Fragen

- Exaktes Modell und Firmware erst nach Lieferung erfassen.
- Erkennt der offene Modus bekannte UND nicht angelernte RFID-Chips ohne Lade-Nebenwirkung?
- Ist ein erneuter Scan derselben Karte zuverlässig erkennbar, auch über Neustarts?
- Reicht Modbus oder ist ergänzend die lokale API für Scan-Zeitpunkt/Ereignis nötig?
- Welche Freigaben sind für die Ausgabe der Kennung erforderlich, und welche weiteren
  Ausgabekanäle werden dadurch aktiviert?
- Zählerauflösung, Reset beim Anstecken, Neustarts, Energie in Ladepausen prüfen.
- Wattbudget → Strom/Phasen: echte Leistungsaufnahme, Mindeststrom, Umschaltzeiten,
  Watchdogs und Wiederanlauf mit Fahrzeug prüfen.
