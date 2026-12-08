import { useCallback, useEffect, useState } from 'react'
import { api, ApiError } from '../api'
import { Icon } from '../components/Icon'
import { Field, PageHeader } from '../components/Layout'
import { useToast } from '../components/Toast'
import { fmtZeit } from '../format'
import type { Fahrzeug, Ladepunkt, Ladepunkte as LadepunkteDaten, Vorgang } from '../types'

/* Ladepunkte: HEMS-Ladepunkt (Anbindung „Über EVMS“) mit dem Anschluss des Wallbox-Providers
   verknüpfen, Live-Zustand der Vermittlung und die letzten Ladevorgänge samt Umordnung. */

const PLAN: Record<string, string> = { ueberschuss: 'Überschuss', schnell: 'Schnell' }
const PROFIL: Record<string, string> = { ladepunkt: 'Ladepunkt', fahrzeug: 'Fahrzeug' }
const ZUGANG: Record<string, string> = { nur_bekannte: 'Nur bekannte Fahrzeuge', frei: 'Frei' }

const kw = (watt: number | null | undefined) =>
  watt == null ? '–' : `${(watt / 1000).toLocaleString('de-DE', { maximumFractionDigits: 1 })} kW`

function zustand(punkt: Ladepunkt): { text: string; klasse: string } {
  const live = punkt.live
  if (!punkt.anschluss) return { text: 'Nicht verknüpft', klasse: 'muted' }
  if (!live) return { text: 'Wartet', klasse: 'muted' }
  if ((live.istleistung_w ?? 0) > 50) return { text: 'Lädt', klasse: 'ok' }
  if (live.freigabe) return { text: 'Bereit', klasse: 'primary' }
  if (live.verbunden === false) return { text: 'Frei', klasse: 'muted' }
  return { text: 'Gesperrt', klasse: 'warn' }
}

export function Ladepunkte() {
  const [daten, setDaten] = useState<LadepunkteDaten | null>(null)
  const [vorgaenge, setVorgaenge] = useState<Vorgang[]>([])
  const [fahrzeuge, setFahrzeuge] = useState<Fahrzeug[]>([])
  const [error, setError] = useState('')
  const [auswahl, setAuswahl] = useState<Record<string, string>>({})
  const [offen, setOffen] = useState<string | null>(null)
  const [korrektur, setKorrektur] = useState({ fahrzeug: '', grund: '' })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)
  const { toast } = useToast()

  const load = useCallback(async () => {
    try {
      const [d, v, f] = await Promise.all([api.ladepunkte(), api.vorgaenge(), api.fahrzeuge()])
      setDaten(d)
      setVorgaenge(v)
      setFahrzeuge(f)
      setError('')
    } catch (cause) {
      setError((cause as Error).message)
    }
  }, [])

  useEffect(() => {
    void load()
    const timer = window.setInterval(() => void load(), 5000)
    return () => window.clearInterval(timer)
  }, [load])

  const name = (id: string | null) => (id ? fahrzeuge.find((f) => f.fahrzeug_id === id)?.name ?? 'Unbekanntes Fahrzeug' : 'Gast')

  const verknuepfen = async (prefix: string, anschluss: string | null) => {
    setSaving(true)
    try {
      await api.verknuepfen(prefix, anschluss)
      toast(anschluss ? `${prefix} ist mit ${anschluss} verknüpft.` : `Verknüpfung von ${prefix} gelöst.`)
      await load()
    } catch (cause) {
      toast((cause as Error).message, 'err')
    } finally {
      setSaving(false)
    }
  }

  const korrigieren = async (vorgang: Vorgang) => {
    setSaving(true)
    try {
      await api.vorgangKorrigieren(vorgang.vorgang_id, korrektur.fahrzeug || null, korrektur.grund.trim())
      toast('Ladevorgang umgeordnet.')
      setOffen(null)
      setErrors({})
      await load()
    } catch (cause) {
      setErrors((cause as ApiError).fieldErrors ?? {})
      toast((cause as Error).message, 'err')
    } finally {
      setSaving(false)
    }
  }

  const evmsAnschluesse = daten?.anschluesse.filter((a) => a.befehlsweg === 'evms') ?? []
  const andere = daten?.anschluesse.filter((a) => a.befehlsweg !== 'evms') ?? []

  return (
    <>
      <PageHeader title="Ladepunkte" subtitle="HEMS-Ladepunkt mit dem Anschluss der Wallbox verknüpfen"
                  actions={<button type="button" className="btn btn-ghost" onClick={() => void load()}><Icon name="refresh" size={16} />Aktualisieren</button>} />
      <div className="content">
        {error ? <div className="alert">{error}</div> : null}
        {!daten && !error ? <div className="center"><div className="spinner" /></div> : null}
        {daten && !daten.hems_erreichbar ? <div className="alert">HEMS-Schnittstelle nicht lesbar – läuft das Add-on Skytech HEMS?</div> : null}
        {daten && !daten.provider_erreichbar ? <div className="alert">Wallbox-Provider nicht lesbar – ist die Integration eingerichtet?</div> : null}
        {daten && daten.ladepunkte.length === 0 ? (
          <div className="card"><div className="empty"><Icon name="evstation" size={40} /><p>Im HEMS ist noch keine Wallbox mit Anbindung „Über EVMS“ eingerichtet.</p></div></div>
        ) : null}

        {daten?.ladepunkte.map((punkt) => {
          const live = punkt.live
          const state = zustand(punkt)
          const gewaehlt = auswahl[punkt.prefix] ?? punkt.anschluss ?? ''
          const optionen = [...evmsAnschluesse.map((a) => a.anschluss)]
          if (punkt.anschluss && !optionen.includes(punkt.anschluss)) optionen.push(punkt.anschluss)
          return (
            <div className="card section-card" key={punkt.prefix}>
              <div className="card-head">
                <div>
                  <h2 className="mono">{punkt.prefix}</h2>
                  <div className="sub">
                    {punkt.im_hems
                      ? `${PLAN[punkt.ladeplan ?? ''] ?? '–'} · Profil ${PROFIL[punkt.profil ?? ''] ?? '–'} · ${ZUGANG[punkt.zugang ?? ''] ?? '–'}`
                      : 'Im HEMS nicht mehr mit Anbindung „Über EVMS“ eingerichtet'}
                  </div>
                </div>
                <div className="spacer" />
                <span className={`pill ${state.klasse}`}>{state.text}</span>
              </div>
              <div className="card-body">
                {live ? (
                  <>
                    <div className="kv-row"><span className="k">Fahrzeug</span>
                      <span className="v">{live.zuordnung_art === 'fahrzeug' ? live.fahrzeug_name : live.zuordnung_art === 'gast' ? 'Gast' : '–'}</span></div>
                    {live.fahrzeugplatz ? <div className="kv-row"><span className="k">Fahrzeugplatz</span><span className="v mono">{live.fahrzeugplatz}</span></div> : null}
                    <div className="kv-row"><span className="k">Ladevorgang seit</span><span className="v">{fmtZeit(live.vorgang_beginn)}</span></div>
                    <div className="kv-row"><span className="k">Budget vom HEMS</span><span className="v">{kw(live.budget_w)}</span></div>
                    <div className="kv-row"><span className="k">Ladeleistung</span><span className="v">{kw(live.istleistung_w)}</span></div>
                    {live.sperrgrund ? <div className="kv-row"><span className="k">Grund</span><span className="v warn">{live.sperrgrund}</span></div> : null}
                    {!live.hems_lebenszeichen ? <div className="kv-row"><span className="k">HEMS</span><span className="v warn">Kein Lebenszeichen – Budget 0</span></div> : null}
                    {live.hinweis ? <p className="hint-box">{live.hinweis}</p> : null}
                  </>
                ) : null}
                {live ? <div className="section-title">Verknüpfung</div> : null}
                <div className="form-grid">
                  <Field label="Anschluss im Wallbox-Provider" hint="Nur Anschlüsse mit Befehlsweg „Skytech EVMS“">
                    <select value={gewaehlt} onChange={(e) => setAuswahl({ ...auswahl, [punkt.prefix]: e.target.value })}>
                      <option value="">– nicht verknüpft –</option>
                      {optionen.map((a) => <option key={a} value={a}>{a}</option>)}
                    </select>
                  </Field>
                </div>
                <div className="inline-actions card-actions">
                  <button type="button" className="btn btn-primary" disabled={saving || gewaehlt === (punkt.anschluss ?? '')}
                          onClick={() => void verknuepfen(punkt.prefix, gewaehlt || null)}>
                    <Icon name="check" size={16} />Speichern
                  </button>
                </div>
              </div>
            </div>
          )
        })}

        {andere.length ? (
          <p className="hint-box section-card">
            Weitere Anschlüsse im Provider ({andere.map((a) => a.anschluss).join(', ')}) haben einen anderen Befehlsweg. Zum Verknüpfen im
            Provider den Befehlsweg „Skytech EVMS“ wählen.
          </p>
        ) : null}

        <div className="card section-card">
          <div className="card-head"><div><h2>Letzte Ladevorgänge</h2><div className="sub">Zeile wählen, um einen Vorgang einem anderen Fahrzeug zuzuordnen</div></div></div>
          {vorgaenge.length === 0 ? <div className="empty"><p>Noch kein Ladevorgang.</p></div> : (
            <div className="table-wrap">
              <table className="data">
                <thead><tr><th>Beginn</th><th>Ende</th><th>Ladepunkt</th><th>Fahrzeug</th><th>Zulassung</th></tr></thead>
                <tbody>
                  {vorgaenge.map((vorgang) => (
                    <tr key={vorgang.vorgang_id} onClick={() => {
                      setOffen(offen === vorgang.vorgang_id ? null : vorgang.vorgang_id)
                      setKorrektur({ fahrzeug: vorgang.fahrzeug_id ?? '', grund: '' })
                      setErrors({})
                    }}>
                      <td>{fmtZeit(vorgang.beginn)}</td>
                      <td>{vorgang.ende ? fmtZeit(vorgang.ende) : 'läuft'}</td>
                      <td className="mono">{vorgang.ladepunkt}</td>
                      <td><span className="cell-title">{name(vorgang.fahrzeug_id)}</span>
                        {vorgang.korrektur_grund ? <span className="cell-sub">Umgeordnet: {vorgang.korrektur_grund}</span> : null}</td>
                      <td>{vorgang.zulassung === 'gast' ? (vorgang.erkannt_ab ? `Gast, erkannt ${fmtZeit(vorgang.erkannt_ab)}` : 'Gast') : 'Fahrzeug'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {offen ? (
            <div className="card-body">
              <div className="form-grid">
                <Field label="Fahrzeug" error={errors.fahrzeug_id} hint="Leer = Gast">
                  <select value={korrektur.fahrzeug} onChange={(e) => setKorrektur({ ...korrektur, fahrzeug: e.target.value })}>
                    <option value="">– Gast –</option>
                    {fahrzeuge.map((f) => <option key={f.fahrzeug_id} value={f.fahrzeug_id}>{f.name}</option>)}
                  </select>
                </Field>
                <Field label="Grund" required error={errors.korrektur_grund}>
                  <input value={korrektur.grund} onChange={(e) => setKorrektur({ ...korrektur, grund: e.target.value })} />
                </Field>
              </div>
              <div className="inline-actions card-actions">
                <button type="button" className="btn btn-ghost" onClick={() => setOffen(null)}>Abbrechen</button>
                <button type="button" className="btn btn-primary" disabled={saving || !korrektur.grund.trim()}
                        onClick={() => { const v = vorgaenge.find((x) => x.vorgang_id === offen); if (v) void korrigieren(v) }}>
                  <Icon name="check" size={16} />Umordnen
                </button>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </>
  )
}
