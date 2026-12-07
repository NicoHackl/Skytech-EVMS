/* Datenverträge zum Add-on-Dienst (app/main.py). Deutsche Feldnamen = Vertrag
   contract_evms_data_insight 0.8. */

export interface AddonInfo {
  name: string
  config_path: string | null
}

export interface Fahrzeug {
  fahrzeug_id: string
  name: string
  kennzeichen: string | null
  kapazitaet_kwh: number | null
  hersteller_modell: string | null
  icon: string | null
  farbe: string | null
  archiviert: boolean
  revision: number
}

export type FahrzeugEntwurf = Omit<Fahrzeug, 'fahrzeug_id' | 'revision'>

export interface Merkmal {
  merkmal_id: string
  art: 'rfid' | 'fahrzeugkennung'
  name: string
  fahrzeug_id: string | null
  gueltig_ab: string
  revision: number
  /** Die rohe Kennung bleibt im Add-on; die Oberfläche sieht nur, ob eine hinterlegt ist. */
  kennung_hinterlegt: boolean
}

export interface MerkmalEntwurf {
  art: Merkmal['art']
  name: string
  fahrzeug_id: string | null
  kennung?: string
}

export interface PlatzEintrag {
  platz: string
  fahrzeug_id: string | null
  gueltig_ab: string
}

export interface Platz {
  platz: string
  fahrzeug_id: string | null
  verlauf: PlatzEintrag[]
}

export interface Ladepunkt {
  prefix: string
  ladeplan: string | null
  profil: string | null
  zugang: string | null
  leistung_w: number | null
  grund: string | null
}

export interface AuswertungZeile {
  gruppe: string
  energie_kwh: number | null
  pv_kwh: number | null
  speicher_kwh: number | null
  netz_kwh: number | null
  kosten_dynamisch_eur: number | null
  kosten_festpreis_eur: number | null
  vorgaenge: number
  bestimmbar: boolean | null
}

export interface Auswertung {
  monat: string
  fahrzeuge: AuswertungZeile[]
  ladepunkte: AuswertungZeile[]
  plaetze: AuswertungZeile[]
  /** gruppe = Merkmal-ID der Gastkennung, leer = ohne Kennung. */
  gaeste: AuswertungZeile[]
}

export interface Status {
  insight: {
    konfiguriert: boolean
    verbunden: boolean
    grund: string | null
    letzter_abgleich: string | null
    verworfen: { art: string; id: string; grund: string; erstellt: string }[]
  }
  postausgang: { eintraege: number; aeltester: string | null; warnung: boolean }
  datei_fehler: string | null
  anzahl: { fahrzeuge: number; merkmale: number; plaetze: number }
  provider_kopplung: boolean
}
