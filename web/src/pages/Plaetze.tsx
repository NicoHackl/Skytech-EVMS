import { useCallback, useEffect, useState } from 'react'
import { api, ApiError } from '../api'
import { Icon } from '../components/Icon'
import { Field, PageHeader } from '../components/Layout'
import { useToast } from '../components/Toast'
import { fmtZeit } from '../format'
import type { Fahrzeug, Platz } from '../types'

/* Fahrzeugplätze wie fahrzeug1: stabile IDs für Helfer (input_*.evms_fahrzeug1_*) und
   Dashboards. Je Zeitraum genau ein reales Fahrzeug; ein Wechsel beginnt ab jetzt. */

export function Plaetze() {
  const [rows, setRows] = useState<Platz[] | null>(null)
  const [fahrzeuge, setFahrzeuge] = useState<Fahrzeug[]>([])
  const [error, setError] = useState('')
  const [platz, setPlatz] = useState('')
  const [fahrzeug, setFahrzeug] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)
  const { toast } = useToast()

  const load = useCallback(async () => {
    try {
      const [p, f] = await Promise.all([api.plaetze(), api.fahrzeuge()])
      setRows(p)
      setFahrzeuge(f)
      setError('')
    } catch (cause) {
      setError((cause as Error).message)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  const name = (id: string | null) => (id ? fahrzeuge.find((f) => f.fahrzeug_id === id)?.name ?? id : 'frei')

  const assign = async () => {
    setSaving(true)
    try {
      await api.platzZuordnen({ platz: platz.trim(), fahrzeug_id: fahrzeug || null })
      toast(`${platz.trim()}: ${name(fahrzeug || null)} ab jetzt.`)
      setPlatz('')
      setFahrzeug('')
      setErrors({})
      await load()
    } catch (cause) {
      setErrors((cause as ApiError).fieldErrors ?? {})
      toast((cause as Error).message, 'err')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <PageHeader title="Fahrzeugplätze" subtitle="Stabile Plätze für Helfer und Dashboards" />
      <div className="content">
        {error ? <div className="alert">{error}</div> : null}
        {!rows && !error ? <div className="center"><div className="spinner" /></div> : null}
        {rows && rows.length === 0 ? (
          <div className="card"><div className="empty"><Icon name="parking" size={40} /><p>Noch kein Fahrzeugplatz. Unten den ersten zuordnen, z. B. fahrzeug1.</p></div></div>
        ) : null}
        {rows?.map((row) => (
          <div className="card section-card" key={row.platz}>
            <div className="card-head"><div><h2 className="mono">{row.platz}</h2><div className="sub">Aktuell: {name(row.fahrzeug_id)}</div></div></div>
            <div className="card-body">
              {row.verlauf.map((entry) => (
                <div className="kv-row" key={entry.gueltig_ab}><span className="k">ab {fmtZeit(entry.gueltig_ab)}</span><span className="v">{name(entry.fahrzeug_id)}</span></div>
              ))}
            </div>
          </div>
        ))}

        <div className="card section-card">
          <div className="card-head"><div><h2>Zuordnen</h2><div className="sub">Gilt ab jetzt; der bisherige Stand bleibt im Verlauf</div></div></div>
          <div className="card-body">
            <div className="form-grid">
              <Field label="Platz" required error={errors.platz} hint="Kleinbuchstaben, Ziffern und _, z. B. fahrzeug1">
                <input value={platz} list="plaetze" onChange={(e) => setPlatz(e.target.value)} />
                <datalist id="plaetze">{rows?.map((row) => <option key={row.platz} value={row.platz} />)}</datalist>
              </Field>
              <Field label="Fahrzeug" error={errors.fahrzeug_id} hint="Leer = Platz wird frei">
                <select value={fahrzeug} onChange={(e) => setFahrzeug(e.target.value)}>
                  <option value="">– frei –</option>
                  {fahrzeuge.filter((f) => !f.archiviert).map((f) => <option key={f.fahrzeug_id} value={f.fahrzeug_id}>{f.name}</option>)}
                </select>
              </Field>
            </div>
            <div className="inline-actions card-actions">
              <button type="button" className="btn btn-primary" disabled={saving || !platz.trim()} onClick={() => void assign()}>
                <Icon name="check" size={16} />{saving ? 'Speichern…' : 'Zuordnen'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
