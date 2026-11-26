# Fahrzeuge, Ladepunkte und Ladehistorie

**Planungsstand 26.11.2026.** EVMS verwaltet die Zuordnungen. Die Langzeitablage
mit Data Insight ist vorgesehen.

| Objekt | Beispiel | Bedeutung |
|---|---|---|
| Virtueller Ladepunkt | Garage | Dauerhaft im HEMS konfiguriert und im EVMS einem physischen Anschluss des Providers zugewiesen. |
| Virtueller Fahrzeugplatz | `fahrzeug1` | Stabile EVMS-ID für Helfer, Ladeeinstellungen und Dashboards, etwa `input_number.evms_fahrzeug1_prioritat`. Ein Platz kann frei sein. |
| Reales Fahrzeug | VW ID7 Nico | Eigene dauerhafte EVMS-Identität, Anzeigename und Ladehistorie. Mehrere Erkennungsmerkmale können auf dasselbe Fahrzeug verweisen. |
| Erkennungsmerkmal | Fahrzeugkennung oder RFID-Chip | EVMS berücksichtigt Art und Quelle. Ein geteilter Chip allein lässt keine eindeutige Fahrzeugzuordnung zu. |
| Ladevorgang | VW in der Garage | Verknüpft Ladepunkt, Zeitraum und gemessene Energieabschnitte mit der damaligen Zulassung und, soweit bekannt, dem realen Fahrzeug. |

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

## Energie und Gäste

Der Provider liefert die an der Wallbox gemessene Energie. EVMS soll Energie
über die Zeit und je Ladevorgang nach realem Fahrzeug, Fahrzeugplatz, Ladepunkt
sowie Fahrzeug und Ladepunkt gemeinsam auswertbar machen. Für Gäste sind die
Gesamtsumme über alle Ladepunkte, die Aufteilung je wiedererkennbarer Kennung und
die bisher unzugeordneten Gastladungen vorgesehen. Ein Vorgang ohne Kennung zählt
zur Gast- und Ladepunktsumme. Seine Fahrzeugidentität bleibt offen.

Ein Gast lädt mit derselben Kennung 8 kWh in der Garage und 5 kWh am
Carport. Weitere 3 kWh in der Garage stammen von einem Gast ohne Kennung.
Das ergibt 16 kWh Gastenergie, davon 13 kWh für die Kennung und 11 kWh in der
Garage. Werden die 13 kWh später einem Fahrzeug zugeordnet, bleibt die insgesamt
gemessene Energie 16 kWh. Jede Auswertung zählt einen Messabschnitt einmal.

Die Wallbox misst die am Anschluss abgegebene Energie. Der Energiezuwachs der
Fahrzeugbatterie erfordert eigene Daten. Messwerte, Ersatzberechnungen und
Datenlücken werden getrennt gekennzeichnet. Zeitabschnitte erlauben eine Aufteilung über Tages-, Monats- und Jahresgrenzen.
Eine Sitzungssumme allein genügt dafür nicht. Wiederholte Übertragung derselben
Abschnitte darf keine Doppelzählung erzeugen.

Die Datenbankmigration und tatsächlichen Funktionssignaturen sind noch nicht implementiert.
Der bestehende [Data-Insight-Vertrag](../contract/contract_evms_data_insight/contract_evms_data_insight.md) beschreibt den bisherigen Entwurf ohne Gastbetrieb. Für die geplante Gast- und Fahrzeugplatzhistorie ist vor der Umsetzung ein gemeinsames Arbeitspaket mit Data Insight erforderlich.
