import { useState } from 'react'
import { api, ApiError } from '../api'
import { Icon } from './Icon'
import { Field } from './Layout'
import { useToast } from './Toast'
import type { Fahrzeug, Merkmal, MerkmalEntwurf } from '../types'

/* Erkennungsmerkmal anlegen oder bearbeiten. Die Kennung (z. B. RFID-UID) bleibt im
   Add-on: sie wird nie angezeigt, nie übertragen und nur neu gesetzt, wenn ein Wert
   eingetragen wird. Ohne Fahrzeug ist das Merkmal eine wiedererkennbare Gastkennung. */

export function MerkmalForm({ merkmal, fahrzeuge, onDone }: {
  merkmal: Merkmal | null; fahrzeuge: Fahrzeug[]; onDone: () => void
}) {
  const [entwurf, setEntwurf] = useState<MerkmalEntwurf>(merkmal
    ? { art: merkmal.art, name: merkmal.name, fahrzeug_id: merkmal.fahrzeug_id }
    : { art: 'rfid', name: '', fahrzeug_id: null })
  const [kennung, setKennung] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)
  const { toast } = useToast()
  const patch = (partial: Partial<MerkmalEntwurf>) => setEntwurf((current) => ({ ...current, ...partial }))

  const save = async () => {
    setSaving(true)
    try {
      await api.merkmalSpeichern(merkmal?.merkmal_id ?? null, kennung.trim() ? { ...entwurf, kennung } : entwurf)
      toast(`„${entwurf.name}" gespeichert.`)
      onDone()
    } catch (error) {
      setErrors((error as ApiError).fieldErrors ?? {})
      toast((error as Error).message, 'err')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="card section-card">
      <div className="card-head"><h2>{merkmal ? `Merkmal „${merkmal.name}" bearbeiten` : 'Neues Erkennungsmerkmal'}</h2></div>
      <div className="card-body">
        <div className="form-grid">
          <Field label="Name" required error={errors.name} hint="z. B. Chip Nico oder Kennung VW">
            <input value={entwurf.name} onChange={(e) => patch({ name: e.target.value })} />
          </Field>
          <Field label="Art" required error={errors.art}>
            <select value={entwurf.art} onChange={(e) => patch({ art: e.target.value as MerkmalEntwurf['art'] })}>
              <option value="rfid">RFID-Chip</option>
              <option value="fahrzeugkennung">Fahrzeugkennung</option>
            </select>
          </Field>
          <Field label="Fahrzeug" error={errors.fahrzeug_id} hint="Leer = Gastkennung ohne Fahrzeug">
            <select value={entwurf.fahrzeug_id ?? ''} onChange={(e) => patch({ fahrzeug_id: e.target.value || null })}>
              <option value="">– Gast –</option>
              {fahrzeuge.filter((f) => !f.archiviert || f.fahrzeug_id === entwurf.fahrzeug_id).map((f) => (
                <option key={f.fahrzeug_id} value={f.fahrzeug_id}>{f.name}</option>
              ))}
            </select>
          </Field>
          <Field label="Kennung" error={errors.kennung}
                 hint={merkmal?.kennung_hinterlegt ? 'Hinterlegt. Leer lassen, um sie zu behalten.' : 'Bleibt im Add-on, wird nie übertragen. Anlernen am Gerät folgt mit der Hardware.'}>
            <input value={kennung} autoComplete="off" onChange={(e) => setKennung(e.target.value)} />
          </Field>
        </div>
        <div className="inline-actions card-actions">
          <button type="button" className="btn btn-ghost" onClick={onDone}>Abbrechen</button>
          <button type="button" className="btn btn-primary" disabled={saving} onClick={() => void save()}>
            <Icon name="check" size={16} />{saving ? 'Speichern…' : 'Speichern'}
          </button>
        </div>
      </div>
    </div>
  )
}
