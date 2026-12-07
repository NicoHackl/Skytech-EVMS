import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { AuswertungTabelle } from '../components/AuswertungTabelle'
import { Icon } from '../components/Icon'
import { Field, PageHeader } from '../components/Layout'
import type { Auswertung as Daten, Merkmal } from '../types'

/* Monatsauswertung aus Data Insight (v_evms_vorgang_tag): je Fahrzeug, Ladepunkt,
   Fahrzeugplatz und Gastkennung. Ausführlicher in Grafana („Skytech Laden“). */

const aktuellerMonat = () => {
  const parts = new Intl.DateTimeFormat('de-DE', { timeZone: 'Europe/Berlin', year: 'numeric', month: '2-digit' })
    .formatToParts(new Date())
  return `${parts.find((p) => p.type === 'year')?.value}-${parts.find((p) => p.type === 'month')?.value}`
}

export function Auswertung() {
  const [monat, setMonat] = useState(aktuellerMonat)
  const [daten, setDaten] = useState<Daten | null>(null)
  const [merkmale, setMerkmale] = useState<Merkmal[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [d, m] = await Promise.all([api.auswertung(monat), api.merkmale()])
      setDaten(d)
      setMerkmale(m)
      setError('')
    } catch (cause) {
      setDaten(null)
      setError((cause as Error).message)
    } finally {
      setLoading(false)
    }
  }, [monat])

  useEffect(() => { void load() }, [load])

  const gast = (id: string) => (id ? merkmale.find((m) => m.merkmal_id === id)?.name ?? id : 'ohne Kennung')
  const [jahr, mon] = monat.split('-')

  return (
    <>
      <PageHeader title="Ladeenergie" subtitle={`Monat ${mon}.${jahr} – Energie, Herkunft und Kosten`}
                  actions={<button type="button" className="btn btn-ghost" onClick={() => void load()}><Icon name="refresh" size={16} />Aktualisieren</button>} />
      <div className="content">
        <div className="card"><div className="card-body">
          <Field label="Monat" hint="Berliner Kalendermonat">
            <input type="month" value={monat} onChange={(e) => e.target.value && setMonat(e.target.value)} />
          </Field>
        </div></div>
        {error ? <div className="alert">Auswertung nicht verfügbar: {error}</div> : null}
        {loading && !daten ? <div className="center"><div className="spinner" /></div> : null}
        {daten ? (
          <>
            <AuswertungTabelle titel="Je Fahrzeug" spalte="Fahrzeug" zeilen={daten.fahrzeuge} />
            <AuswertungTabelle titel="Je Ladepunkt" spalte="Ladepunkt" zeilen={daten.ladepunkte} />
            <AuswertungTabelle titel="Je Fahrzeugplatz" spalte="Platz" zeilen={daten.plaetze} />
            <AuswertungTabelle titel="Gäste" spalte="Kennung" zeilen={daten.gaeste} name={gast} />
          </>
        ) : null}
      </div>
    </>
  )
}
