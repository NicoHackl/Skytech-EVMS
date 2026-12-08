import { type ReactNode, useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Icon } from './Icon'
import { useToast } from './Toast'
import type { Einrichtung as Daten } from '../types'

/* Geführte Ersteinrichtung eines Fahrzeugs: Erkennungsmerkmal, Fahrzeugplatz und die
   Helfer des Platzes in Home Assistant (oder Ersatzwerte im EVMS). Die Helfer legt der
   Betreiber an; das EVMS liefert den YAML-Block dafür. */

const HELFER: Record<string, string> = {
  ladeplan: 'Ladeplan', prioritat: 'Priorität', min_technisch_w: 'Technisches Minimum',
  max_technisch_w: 'Technisches Maximum', freigabe: 'Ladefreigabe',
}

function Zeile({ ok, titel, text, children }: { ok: boolean | null; titel: string; text?: string; children?: ReactNode }) {
  return (
    <div className="check-row">
      <span className={ok === null ? 'muted' : ok ? 'ok' : 'warn'}><Icon name={ok ? 'check' : ok === null ? 'info' : 'warning'} size={18} /></span>
      <div className="grow"><strong>{titel}</strong>{text ? <small>{text}</small> : null}</div>
      {children}
    </div>
  )
}

export function Einrichtung({ fahrzeugId, onChanged }: { fahrzeugId: string; onChanged: () => void }) {
  const [daten, setDaten] = useState<Daten | null>(null)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const { toast } = useToast()

  const load = useCallback(async () => {
    try {
      setDaten(await api.einrichtung(fahrzeugId))
      setError('')
    } catch (cause) {
      setError((cause as Error).message)
    }
  }, [fahrzeugId])

  useEffect(() => { void load() }, [load])

  const platzZuordnen = async (platz: string) => {
    setSaving(true)
    try {
      await api.platzZuordnen({ platz, fahrzeug_id: fahrzeugId })
      toast(`Fahrzeug steht ab jetzt auf ${platz}.`)
      await load()
      onChanged()
    } catch (cause) {
      toast((cause as Error).message, 'err')
    } finally {
      setSaving(false)
    }
  }

  const kopieren = async () => {
    if (!daten) return
    try {
      await navigator.clipboard.writeText(daten.yaml)
      toast('YAML kopiert.')
    } catch {
      toast('Kopieren nicht möglich – bitte markieren und kopieren.', 'err')
    }
  }

  if (error) return <div className="alert">{error}</div>
  if (!daten) return <div className="center"><div className="spinner" /></div>
  const platz = daten.platz ?? daten.platz_vorschlag
  return (
    <div>
      <Zeile ok={daten.merkmale > 0} titel="Erkennungsmerkmal"
             text={daten.merkmale > 0 ? `${daten.merkmale} hinterlegt` : 'Ohne Karte oder Fahrzeugkennung erkennt das EVMS das Fahrzeug nicht.'}>
        {daten.merkmale === 0 ? <Link className="btn btn-ghost" to="/merkmale">Anlegen</Link> : null}
      </Zeile>
      <Zeile ok={daten.platz !== null} titel="Fahrzeugplatz"
             text={daten.platz ? daten.platz : 'Ohne Platz lädt das Fahrzeug wie ein Gast mit den Einstellungen des Ladepunkts.'}>
        {daten.platz ? null : (
          <button type="button" className="btn btn-primary" disabled={saving} onClick={() => void platzZuordnen(daten.platz_vorschlag)}>
            {daten.platz_vorschlag} zuordnen
          </button>
        )}
      </Zeile>
      {Object.entries(HELFER).map(([key, titel]) => {
        const vorhanden = daten.helfer[key]
        const ersatz = key === 'freigabe' ? null : daten.ersatz[key as keyof Daten['ersatz']]
        const ok = vorhanden === null ? null : vorhanden || ersatz != null
        const text = vorhanden === null ? `${daten.helfer_ids[key]} – Home Assistant nicht lesbar`
          : vorhanden ? daten.helfer_ids[key]
            : ersatz != null ? `${daten.helfer_ids[key]} fehlt, Ersatzwert ${ersatz} gilt`
              : key === 'freigabe' ? `${daten.helfer_ids[key]} fehlt – ohne Freigabe lädt das Fahrzeug nicht (kein Ersatz)`
                : `${daten.helfer_ids[key]} fehlt – Helfer anlegen oder Ersatzwert setzen`
        return <Zeile key={key} ok={ok} titel={titel} text={text} />
      })}
      <div className="section-title">Helfer für {platz} (configuration.yaml)</div>
      <pre className="code-block">{daten.yaml}</pre>
      <div className="inline-actions card-actions">
        <button type="button" className="btn btn-ghost" onClick={() => void kopieren()}><Icon name="copy" size={16} />YAML kopieren</button>
      </div>
      <p className="hint-box">Nach dem Einfügen in Home Assistant die YAML-Konfiguration neu laden. Ersatzwerte setzt du auf der Seite <Link to="/plaetze">Fahrzeugplätze</Link>.</p>
    </div>
  )
}
