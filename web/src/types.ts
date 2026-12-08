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

export interface PlatzErsatz {
  ladeplan: 'ueberschuss' | 'schnell' | null
  prioritat: number | null
  min_technisch_w: number | null
  max_technisch_w: number | null
}

export interface Platz {
  platz: string
  fahrzeug_id: string | null
  verlauf: PlatzEintrag[]
  /** Ersatzwerte, falls Helfer des Platzes fehlen; die Freigabe wird nie ersetzt. */
  ersatz: PlatzErsatz | null
}

export interface Einrichtung {
  fahrzeug_id: string
  platz: string | null
  platz_vorschlag: string
  merkmale: number
  /** true = Helfer vorhanden, false = fehlt, null = Home Assistant nicht lesbar. */
  helfer: Record<string, boolean | null>
  helfer_ids: Record<string, string>
  ersatz: PlatzErsatz
  yaml: string
}

/** Live-Zustand eines verknüpften Ladepunkts aus der Ladevermittlung. */
export interface LadepunktLive {
  verbunden: boolean | null
  zuordnung_art: 'fahrzeug' | 'gast' | 'keine'
  fahrzeug_name: string | null
  fahrzeugplatz: string | null
  freigabe: boolean
  sperrgrund: string | null
  budget_w: number
  istleistung_w: number | null
  vorgang_beginn: string | null
  hinweis: string | null
  hems_lebenszeichen: boolean
  provider_ok: boolean
}

export interface Ladepunkt {
  prefix: string
  ladeplan: string | null
  profil: string | null
  zugang: string | null
  leistung_w: number | null
  grund: string | null
  im_hems: boolean
  anschluss: string | null
  live: LadepunktLive | null
}

export interface Anschluss {
  anschluss: string
  befehlsweg: string
  verbunden: boolean | null
}

export interface Ladepunkte {
  ladepunkte: Ladepunkt[]
  hems_erreichbar: boolean
  anschluesse: Anschluss[]
  provider_erreichbar: boolean
}

export interface Vorgang {
  vorgang_id: string
  revision: number
  ladepunkt: string
  beginn: string
  ende: string | null
  zulassung: 'fahrzeug' | 'gast'
  fahrzeug_id: string | null
  merkmal_id: string | null
  erkannt_ab: string | null
  korrektur_grund?: string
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
  /** null = noch kein Zyklus gelaufen (oder kein Supervisor). */
  home_assistant: boolean | null
}
