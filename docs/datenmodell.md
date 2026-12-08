# Fahrzeuge, Ladepunkte und Ladehistorie

**Stand 08.12.2026.** EVMS verwaltet die Zuordnungen und Ladevorgänge (Add-on 0.2.0); die
Langzeitablage liegt in Data Insight.

| Objekt | Beispiel | Bedeutung |
|---|---|---|
| Virtueller Ladepunkt | Garage | Dauerhaft im HEMS konfiguriert und im EVMS einem physischen Anschluss des Providers zugewiesen. |
| Virtueller Fahrzeugplatz | `fahrzeug1` | Stabile EVMS-ID für Helfer, Ladeeinstellungen und Dashboards, etwa `input_number.evms_fahrzeug1_prioritat`. Ein Platz kann frei sein. |
| Reales Fahrzeug | VW ID7 Nico | Eigene dauerhafte EVMS-Identität, Anzeigename und Ladehistorie; optional Kennzeichen, Batteriekapazität (kWh), Hersteller und Modell, Icon und Farbe. Mehrere Erkennungsmerkmale können auf dasselbe Fahrzeug verweisen. |
| Erkennungsmerkmal | Fahrzeugkennung oder RFID-Chip | EVMS berücksichtigt Art und Quelle. Ein geteilter Chip allein lässt keine eindeutige Fahrzeugzuordnung zu. |
| Ladevorgang | VW in der Garage | Verknüpft Ladepunkt und Zeitraum mit der damaligen Zulassung und, soweit bekannt, dem realen Fahrzeug. Die Energie ergibt sich in Data Insight aus der HEMS-Reihe des Ladepunkts. |

## Wechsel und rückwirkende Zuordnung

Ein Fahrzeugplatz und ein reales Fahrzeug sind pro Zeitraum 1:1 verknüpft.
Beim Wechsel vom VW zum Audi endet die erste Zuordnung und die zweite beginnt.
Helfer und Dashboard behalten ihren Fahrzeugplatz. Auswertbar sind der VW, der
Audi und die Summe für `fahrzeug1` über die jeweils zugeordneten Zeiträume.
Der Wechsel zwischen Garage und Carport betrifft nur den aktuellen Ladevorgang.

Wird ein häufiger Gast später auf `fahrzeug3` geführt, kann der Betreiber alle
früheren eindeutig erkannten Ladungen einbeziehen oder die Zuordnung ab einem
gewählten Datum gelten lassen, etwa ab dem Kauf des Autos. Die damalige Zulassung
als Gast bleibt am Vorgang sichtbar. EVMS hält Korrekturen nachvollziehbar und
archiviert ausgemusterte Fahrzeuge samt ihrer bisherigen Ladevorgänge.

## Ladevorgang und Erkennung (V1)

Ein Ladevorgang reicht vom Anstecken bis zum Abstecken. Pausen und mehrere
Ladephasen gehören dazu. Ein RFID-Scan zählt zum Vorgang, wenn er bis zu
2 Minuten vor dem Anstecken (einstellbar) oder danach bis zum Abstecken erfolgt.

Lädt ein Auto im freien Modus zunächst als Gast und wird später erkannt, gelten
ab Erkennung Profil und Freigabe des Fahrzeugs mit neuer Zuordnungskennung.
Historisch gehört der ganze Vorgang dem Fahrzeug, die Gastzulassung bis zur
Erkennung bleibt sichtbar. Im Modus „Nur bekannte Fahrzeuge“ lädt das Auto erst
nach der Erkennung.

Ist der Vorgang bereits eindeutig zugeordnet, ändert ein Scan einer anderen
bekannten Karte nichts. EVMS zeigt einen Hinweis. Der Betreiber kann im EVMS
manuell umordnen, auch rückwirkend.

## Energie und Gäste

Der Provider liefert den an der Wallbox gemessenen Zählerstand. EVMS reicht ihn als
`<prefix>_energie_wh` an das HEMS durch; das HEMS schreibt die Energie je Minute nach Data
Insight. EVMS selbst überträgt keine Energie, nur Vorgänge und Zuordnungen. Ausgewertet wird
über die Zeit und je Ladevorgang nach realem Fahrzeug, Fahrzeugplatz, Ladepunkt
sowie Fahrzeug und Ladepunkt gemeinsam auswertbar machen. Für Gäste sind die
Gesamtsumme über alle Ladepunkte, die Aufteilung je wiedererkennbarer Kennung und
die bisher unzugeordneten Gastladungen vorgesehen. Ein Vorgang ohne Kennung zählt
zur Gast- und Ladepunktsumme. Seine Fahrzeugidentität bleibt offen.

Ein Gast lädt mit derselben Kennung 8 kWh in der Garage und 5 kWh am
Carport. Weitere 3 kWh in der Garage stammen von einem Gast ohne Kennung.
Das ergibt 16 kWh Gastenergie, davon 13 kWh für die Kennung und 11 kWh in der
Garage. Werden die 13 kWh später einem Fahrzeug zugeordnet, bleibt die insgesamt
gemessene Energie 16 kWh. Jede Auswertung zählt eine Minute einmal.

Herkunft (PV, Speicher, Netz) und Kosten berechnet Data Insight nach der
[vereinbarten Regel](../contract/contract_evms_data_insight/contract_evms_data_insight.md#herkunft-und-kosten-v1-data-insight-implementiert).
Die Wallbox misst die am Anschluss abgegebene Energie. Der Energiezuwachs der
Fahrzeugbatterie erfordert eigene Daten. Messwerte, Ersatzberechnungen und
Datenlücken werden getrennt gekennzeichnet. Die Minutenwerte erlauben eine Aufteilung über
Tages-, Monats- und Jahresgrenzen. Nach Abschluss hält Data Insight die Energie je Vorgang
und Berliner Tag fest. Korrekturen nur im EVMS, jede als Revision; Aufbewahrung unbegrenzt.

Tabellen, Funktionen und Sichten: [Vertrag EVMS–Data Insight 0.8](../contract/contract_evms_data_insight/contract_evms_data_insight.md#datenmodell-und-funktionen-08-data-insight-implementiert).
Data-Insight-Seite implementiert (D-029); EVMS schreibt seit 0.2.0 auch Ladevorgänge.
