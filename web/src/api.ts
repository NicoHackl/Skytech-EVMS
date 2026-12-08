import type {
  AddonInfo, Auswertung, Einrichtung, Fahrzeug, FahrzeugEntwurf, Ladepunkte, Merkmal, MerkmalEntwurf, Platz, PlatzEintrag,
  PlatzErsatz, Status, Vorgang,
} from './types'

/* Einziger Ort mit fetch. Relative Pfade ohne führenden Schrägstrich, weil die
   Oberfläche unter dem HA-Ingress-Präfix läuft. */

export class ApiError extends Error {
  constructor(message: string, public status: number, public fieldErrors: Record<string, string> = {}) {
    super(message)
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  const response = await fetch(`api${path}`, { ...options, headers })
  const isJson = response.headers.get('content-type')?.includes('application/json')
  const body: unknown = isJson ? await response.json() : await response.text()
  if (!response.ok) {
    const errorBody = isJson && typeof body === 'object' && body !== null ? body as Record<string, unknown> : undefined
    const text = errorBody?.error ?? body
    const message = response.status === 401
      ? 'Sitzung abgelaufen – bitte die Seite neu laden.'
      : typeof text === 'string' && text ? text : `Anfrage fehlgeschlagen (${response.status}).`
    throw new ApiError(message, response.status, (errorBody?.field_errors ?? {}) as Record<string, string>)
  }
  return body as T
}

const send = (method: string, body: unknown) => ({ method, body: JSON.stringify(body) })

export const api = {
  addon: () => request<AddonInfo>('/addon'),
  status: () => request<Status>('/status'),
  fahrzeuge: () => request<{ fahrzeuge: Fahrzeug[] }>('/fahrzeuge').then((b) => b.fahrzeuge),
  fahrzeugSpeichern: (id: string | null, entwurf: FahrzeugEntwurf) =>
    request<Fahrzeug>(id ? `/fahrzeuge/${id}` : '/fahrzeuge', send(id ? 'PUT' : 'POST', entwurf)),
  einrichtung: (id: string) => request<Einrichtung>(`/fahrzeuge/${encodeURIComponent(id)}/einrichtung`),
  merkmale: () => request<{ merkmale: Merkmal[] }>('/merkmale').then((b) => b.merkmale),
  merkmalSpeichern: (id: string | null, entwurf: MerkmalEntwurf) =>
    request<Merkmal>(id ? `/merkmale/${id}` : '/merkmale', send(id ? 'PUT' : 'POST', entwurf)),
  plaetze: () => request<{ plaetze: Platz[] }>('/plaetze').then((b) => b.plaetze),
  platzVorschlag: () => request<{ vorschlag: string }>('/plaetze').then((b) => b.vorschlag),
  platzZuordnen: (eintrag: { platz: string; fahrzeug_id: string | null }) =>
    request<PlatzEintrag>('/plaetze', send('POST', eintrag)),
  auswertung: (monat: string) => request<Auswertung>(`/auswertung?monat=${encodeURIComponent(monat)}`),
  ladepunkte: () => request<Ladepunkte>('/ladepunkte'),
  verknuepfen: (prefix: string, anschluss: string | null) =>
    request<{ prefix: string; anschluss: string | null }>(`/ladepunkte/${encodeURIComponent(prefix)}`, send('PUT', { anschluss })),
  ersatzSpeichern: (platz: string, ersatz: PlatzErsatz) =>
    request<PlatzErsatz & { platz: string }>(`/plaetze/${encodeURIComponent(platz)}/ersatz`, send('PUT', ersatz)),
  vorgaenge: () => request<{ vorgaenge: Vorgang[] }>('/vorgaenge').then((b) => b.vorgaenge),
  vorgangKorrigieren: (id: string, fahrzeug_id: string | null, korrektur_grund: string) =>
    request<Vorgang>(`/vorgaenge/${encodeURIComponent(id)}`, send('PUT', { fahrzeug_id, korrektur_grund })),
}
