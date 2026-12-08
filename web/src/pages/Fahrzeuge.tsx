import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { Einrichtung } from '../components/Einrichtung'
import { FahrzeugForm } from '../components/FahrzeugForm'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/Layout'
import type { Fahrzeug, Platz } from '../types'

/* Reale Fahrzeuge. Gelöscht wird nicht, sondern archiviert – die Historie bleibt. */

export function Fahrzeuge() {
  const [rows, setRows] = useState<Fahrzeug[] | null>(null)
  const [error, setError] = useState('')
  const [edit, setEdit] = useState<Fahrzeug | 'neu' | null>(null)
  const [plaetze, setPlaetze] = useState<Platz[]>([])
  const [offen, setOffen] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const [f, p] = await Promise.all([api.fahrzeuge(), api.plaetze()])
      setRows(f)
      setPlaetze(p)
      setError('')
    } catch (cause) {
      setError((cause as Error).message)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  const done = (neu?: Fahrzeug) => {
    setEdit(null)
    if (neu) setOffen(neu.fahrzeug_id)
    void load()
  }
  const platzVon = (id: string) => plaetze.find((p) => p.fahrzeug_id === id)?.platz ?? null

  return (
    <>
      <PageHeader title="Fahrzeuge" subtitle="Reale Fahrzeuge mit eigener Ladehistorie"
                  actions={<button type="button" className="btn btn-primary" onClick={() => setEdit('neu')}><Icon name="plus" size={16} />Fahrzeug anlegen</button>} />
      <div className="content">
        {error ? <div className="alert">{error}</div> : null}
        {edit ? <FahrzeugForm key={edit === 'neu' ? 'neu' : edit.fahrzeug_id} fahrzeug={edit === 'neu' ? null : edit} onDone={done} /> : null}
        {!rows && !error ? <div className="center"><div className="spinner" /></div> : null}
        {rows && rows.length === 0 && !edit ? (
          <div className="card"><div className="empty">
            <Icon name="car" size={40} />
            <p>Noch kein Fahrzeug angelegt.</p>
            <button type="button" className="btn btn-primary" onClick={() => setEdit('neu')}><Icon name="plus" size={16} />Erstes Fahrzeug anlegen</button>
          </div></div>
        ) : null}
        {rows && rows.length > 0 ? (
          <div className="card section-card">
            <div className="table-wrap">
              <table className="data readonly">
                <thead><tr><th>Fahrzeug</th><th>Kennzeichen</th><th>Kapazität</th><th>Fahrzeugplatz</th><th>Stand</th><th /></tr></thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.fahrzeug_id}>
                      <td><span className="cell-title">{row.name}</span><span className="cell-sub">{row.hersteller_modell ?? row.fahrzeug_id}</span></td>
                      <td>{row.kennzeichen ?? '–'}</td>
                      <td>{row.kapazitaet_kwh != null ? `${row.kapazitaet_kwh.toLocaleString('de-DE')} kWh` : '–'}</td>
                      <td>{platzVon(row.fahrzeug_id) ? <span className="mono">{platzVon(row.fahrzeug_id)}</span> : <span className="pill warn">Kein Platz</span>}</td>
                      <td>{row.archiviert ? <span className="pill muted">Archiviert</span> : <span className="pill ok">Aktiv</span>}</td>
                      <td><div className="row-actions">
                        <button type="button" className="icon-btn" aria-label={`Einrichtung von ${row.name} prüfen`}
                                onClick={() => setOffen(offen === row.fahrzeug_id ? null : row.fahrzeug_id)}>
                          <Icon name="list" size={16} />
                        </button>
                        <button type="button" className="icon-btn" aria-label={`${row.name} bearbeiten`} onClick={() => setEdit(row)}>
                          <Icon name="edit" size={16} />
                        </button>
                      </div></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : null}
        {offen && rows?.some((row) => row.fahrzeug_id === offen) ? (
          <div className="card section-card">
            <div className="card-head"><div><h2>Einrichtung: {rows.find((row) => row.fahrzeug_id === offen)?.name}</h2>
              <div className="sub">Was dem Fahrzeug noch fehlt, damit es mit eigenen Werten lädt</div></div>
              <div className="spacer" />
              <button type="button" className="icon-btn" aria-label="Schließen" onClick={() => setOffen(null)}><Icon name="close" size={16} /></button>
            </div>
            <div className="card-body"><Einrichtung key={offen} fahrzeugId={offen} onChanged={() => void load()} /></div>
          </div>
        ) : null}
      </div>
    </>
  )
}
