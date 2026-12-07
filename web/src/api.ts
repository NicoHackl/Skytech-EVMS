import type {
  AddonInfo, Auswertung, Fahrzeug, FahrzeugEntwurf, Ladepunkt, Merkmal, MerkmalEntwurf, Platz, PlatzEintrag, Status,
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
  merkmale: () => request<{ merkmale: Merkmal[] }>('/merkmale').then((b) => b.merkmale),
  merkmalSpeichern: (id: string | null, entwurf: MerkmalEntwurf) =>
    request<Merkmal>(id ? `/merkmale/${id}` : '/merkmale', send(id ? 'PUT' : 'POST', entwurf)),
  plaetze: () => request<{ plaetze: Platz[] }>('/plaetze').then((b) => b.plaetze),
  platzZuordnen: (eintrag: { platz: string; fahrzeug_id: string | null }) =>
    request<PlatzEintrag>('/plaetze', send('POST', eintrag)),
  auswertung: (monat: string) => request<Auswertung>(`/auswertung?monat=${encodeURIComponent(monat)}`),
  ladepunkte: () => request<{ ladepunkte: Ladepunkt[]; hems_erreichbar: boolean }>('/ladepunkte'),
}
