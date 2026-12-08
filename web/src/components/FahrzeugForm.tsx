import { useEffect, useState } from 'react'
import { api, ApiError } from '../api'
import { Icon } from './Icon'
import { Field } from './Layout'
import { useToast } from './Toast'
import type { Fahrzeug, FahrzeugEntwurf } from '../types'

/* Anlegen und Bearbeiten eines Fahrzeugs. Nur der Name ist Pflicht. Beim Anlegen wird der
   nächste freie Fahrzeugplatz vorgeschlagen; danach öffnet sich die Einrichtungsprüfung. */

const leer: FahrzeugEntwurf = {
  name: '', kennzeichen: null, kapazitaet_kwh: null, hersteller_modell: null, icon: null, farbe: null, archiviert: false,
}

const text = (value: string) => (value.trim() ? value : null)

export function FahrzeugForm({ fahrzeug, onDone }: { fahrzeug: Fahrzeug | null; onDone: (neu?: Fahrzeug) => void }) {
  const [entwurf, setEntwurf] = useState<FahrzeugEntwurf>(fahrzeug ? { ...fahrzeug } : leer)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)
  const { toast } = useToast()
  const [platz, setPlatz] = useState('')
  useEffect(() => {
    if (!fahrzeug) api.platzVorschlag().then(setPlatz).catch(() => setPlatz(''))
  }, [fahrzeug])
  const patch = (partial: Partial<FahrzeugEntwurf>) => setEntwurf((current) => ({ ...current, ...partial }))

  const save = async () => {
    setSaving(true)
    try {
      const saved = await api.fahrzeugSpeichern(fahrzeug?.fahrzeug_id ?? null, entwurf)
      if (!fahrzeug && platz.trim()) {
        try {
          await api.platzZuordnen({ platz: platz.trim(), fahrzeug_id: saved.fahrzeug_id })
        } catch (cause) {
          toast(`Fahrzeug gespeichert, Platz nicht zugeordnet: ${(cause as Error).message}`, 'err')
          onDone(saved)
          return
        }
      }
      toast(`„${entwurf.name}" gespeichert.`)
      onDone(fahrzeug ? undefined : saved)
    } catch (error) {
      setErrors((error as ApiError).fieldErrors ?? {})
      toast((error as Error).message, 'err')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="card section-card">
      <div className="card-head"><h2>{fahrzeug ? `Fahrzeug „${fahrzeug.name}" bearbeiten` : 'Neues Fahrzeug'}</h2></div>
      <div className="card-body">
        <div className="form-grid">
          <Field label="Name" required error={errors.name} hint="Anzeigename, z. B. VW ID7 Nico">
            <input value={entwurf.name} onChange={(e) => patch({ name: e.target.value })} />
          </Field>
          {!fahrzeug ? (
            <Field label="Fahrzeugplatz" hint="Stabile ID für die Helfer, z. B. fahrzeug1. Leer = ohne Platz, lädt wie ein Gast">
              <input value={platz} onChange={(e) => setPlatz(e.target.value)} />
            </Field>
          ) : null}
          <Field label="Kennzeichen" error={errors.kennzeichen}>
            <input value={entwurf.kennzeichen ?? ''} onChange={(e) => patch({ kennzeichen: text(e.target.value) })} />
          </Field>
          <Field label="Hersteller und Modell" error={errors.hersteller_modell}>
            <input value={entwurf.hersteller_modell ?? ''} onChange={(e) => patch({ hersteller_modell: text(e.target.value) })} />
          </Field>
          <Field label="Batteriekapazität (kWh)" error={errors.kapazitaet_kwh} hint="Optional, für spätere Ladepläne">
            <input type="number" min={0} step="any" value={entwurf.kapazitaet_kwh ?? ''}
                   onChange={(e) => patch({ kapazitaet_kwh: e.target.value === '' ? null : Number(e.target.value) })} />
          </Field>
          <Field label="Icon" error={errors.icon} hint="Für Dashboards, z. B. mdi:car-electric">
            <input value={entwurf.icon ?? ''} onChange={(e) => patch({ icon: text(e.target.value) })} />
          </Field>
          <Field label="Farbe" error={errors.farbe} hint="Für Dashboards, z. B. #18bcf2">
            <input value={entwurf.farbe ?? ''} onChange={(e) => patch({ farbe: text(e.target.value) })} />
          </Field>
          {fahrzeug ? (
            <label className="switch wide">
              <input type="checkbox" checked={entwurf.archiviert} onChange={(e) => patch({ archiviert: e.target.checked })} />
              <span className="track" />
              <span className="switch-label">Archiviert<small>Ausgemustert; die Ladehistorie bleibt erhalten.</small></span>
            </label>
          ) : null}
        </div>
        <div className="inline-actions card-actions">
          <button type="button" className="btn btn-ghost" onClick={() => onDone()}>Abbrechen</button>
          <button type="button" className="btn btn-primary" disabled={saving} onClick={() => void save()}>
            <Icon name="check" size={16} />{saving ? 'Speichern…' : 'Speichern'}
          </button>
        </div>
      </div>
    </div>
  )
}
