# Sicherheit und Datenhaltung

RFID ist im geplanten Betrieb eine Zuordnungshilfe und kein Beweis für die Identität
des angeschlossenen Fahrzeugs. Keine Sicherheitszusage zur Authentifizierung ableiten.
RFID-Kennungen und Ladezeiten können personenbezogen sein. Die rohe Kennung liegt nur in `/data/evms.json` (im HA-Backup), erscheint nicht in der Oberfläche, nicht im Log und nicht in Data Insight; Kennungen nicht in normale
Logs schreiben, Zugriff auf Verwaltung und Historie über HA beziehungsweise eigene DB-Rolle.
Seit 0.2.0 legt EVMS eine unbekannte Karte als Gastkennung an; auch deren Kennung bleibt nur in
`/data/evms.json`. `sensor.evms_schnittstelle` enthält keine Kennung. Die gelesene UID steht
allerdings im Attribut `<a>_rfid_scan` des Providers in Home Assistant (Vertrag EVMS–Provider)
und damit in dessen Verlauf, solange der Recorder sie nicht ausschließt.

Ein Ausfall von Data Insight darf keine veraltete Ladezuordnung aktivieren.
Puffer und Betriebsstand müssen nach Wiederanlauf geprüft und Übertragungen idempotent sein.
Datenlücken ausdrücklich markieren. Zählerdifferenzen können Gesamtenergie rekonstruieren,
aber keine unbekannte Fahrzeugzuordnung oder den exakten zeitlichen Verlauf beweisen.

Hardwarezugriff ausschließlich über den Provider. Pro Anschluss ein Befehlsgeber.
EVMS- und HEMS-Lebenszeichen getrennt prüfen; ein lebendes EVMS darf eine abgelaufene
HEMS-Vorgabe nicht erneuern. Schutzfunktionen des Geräts bleiben maßgeblich.
