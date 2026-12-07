import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/Layout'
import { MerkmalForm } from '../components/MerkmalForm'
import { fmtZeit } from '../format'
import type { Fahrzeug, Merkmal } from '../types'

/* RFID-Chips und Fahrzeugkennungen. Ein geteilter Chip allein identifiziert kein Auto. */

const ART: Record<string, string> = { rfid: 'RFID-Chip', fahrzeugkennung: 'Fahrzeugkennung' }

export function Merkmale() {
  const [rows, setRows] = useState<Merkmal[] | null>(null)
  const [fahrzeuge, setFahrzeuge] = useState<Fahrzeug[]>([])
  const [error, setError] = useState('')
  const [edit, setEdit] = useState<Merkmal | 'neu' | null>(null)

  const load = useCallback(async () => {
    try {
      const [m, f] = await Promise.all([api.merkmale(), api.fahrzeuge()])
      setRows(m)
      setFahrzeuge(f)
      setError('')
    } catch (cause) {
      setError((cause as Error).message)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  const name = (id: string | null) => (id ? fahrzeuge.find((f) => f.fahrzeug_id === id)?.name ?? id : 'Gast')
  const done = () => { setEdit(null); void load() }

  return (
    <>
      <PageHeader title="Erkennungsmerkmale" subtitle="RFID-Chips und Fahrzeugkennungen"
                  actions={<button type="button" className="btn btn-primary" onClick={() => setEdit('neu')}><Icon name="plus" size={16} />Merkmal anlegen</button>} />
      <div className="content">
        {error ? <div className="alert">{error}</div> : null}
        {edit ? <MerkmalForm key={edit === 'neu' ? 'neu' : edit.merkmal_id} merkmal={edit === 'neu' ? null : edit}
                             fahrzeuge={fahrzeuge} onDone={done} /> : null}
        {!rows && !error ? <div className="center"><div className="spinner" /></div> : null}
        {rows && rows.length === 0 && !edit ? (
          <div className="card"><div className="empty">
            <Icon name="chip" size={40} />
            <p>Noch kein Erkennungsmerkmal angelegt.</p>
            <button type="button" className="btn btn-primary" onClick={() => setEdit('neu')}><Icon name="plus" size={16} />Erstes Merkmal anlegen</button>
          </div></div>
        ) : null}
        {rows && rows.length > 0 ? (
          <div className="card section-card">
            <div className="table-wrap">
              <table className="data readonly">
                <thead><tr><th>Merkmal</th><th>Fahrzeug</th><th>Seit</th><th>Kennung</th><th /></tr></thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.merkmal_id}>
                      <td><span className="cell-title">{row.name}</span><span className="cell-sub">{ART[row.art]}</span></td>
                      <td>{name(row.fahrzeug_id)}</td>
                      <td>{fmtZeit(row.gueltig_ab)}</td>
                      <td>{row.kennung_hinterlegt ? <span className="pill ok">Hinterlegt</span> : <span className="pill muted">Fehlt</span>}</td>
                      <td><div className="row-actions">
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
      </div>
    </>
  )
}
