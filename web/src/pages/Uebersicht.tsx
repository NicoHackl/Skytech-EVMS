import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/Layout'
import { fmtZeit } from '../format'
import type { Ladepunkte, Status } from '../types'

/* Übersicht: Bestand, Abgleich mit Data Insight und Zustand der Ladepunkte. */

export function Uebersicht() {
  const [status, setStatus] = useState<Status | null>(null)
  const [punkte, setPunkte] = useState<Ladepunkte | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    try {
      const [s, p] = await Promise.all([api.status(), api.ladepunkte()])
      setStatus(s)
      setPunkte(p)
      setError('')
    } catch (cause) {
      setError((cause as Error).message)
    }
  }, [])

  useEffect(() => {
    void load()
    const timer = window.setInterval(() => void load(), 10000)
    return () => window.clearInterval(timer)
  }, [load])

  const insight = status?.insight
  return (
    <>
      <PageHeader title="Übersicht" subtitle="Fahrzeugverwaltung und Abgleich mit Data Insight"
                  actions={<button type="button" className="btn btn-ghost" onClick={() => void load()}><Icon name="refresh" size={16} />Aktualisieren</button>} />
      <div className="content">
        {error ? <div className="alert">{error}</div> : null}
        {status?.datei_fehler ? <div className="alert">{status.datei_fehler} – Änderungen sind gesperrt.</div> : null}
        {!status && !error ? <div className="center"><div className="spinner" /></div> : null}
        {status && insight ? (
          <>
            <div className="tiles">
              <Link className="tile" to="/fahrzeuge"><div className="tile-icon"><Icon name="car" /></div><h3>Fahrzeuge</h3><div className="num">{status.anzahl.fahrzeuge}</div><p>Reale Fahrzeuge</p></Link>
              <Link className="tile" to="/merkmale"><div className="tile-icon"><Icon name="chip" /></div><h3>Erkennungsmerkmale</h3><div className="num">{status.anzahl.merkmale}</div><p>RFID und Fahrzeugkennung</p></Link>
              <Link className="tile" to="/plaetze"><div className="tile-icon"><Icon name="parking" /></div><h3>Fahrzeugplätze</h3><div className="num">{status.anzahl.plaetze}</div><p>Stabile Plätze für Helfer</p></Link>
            </div>

            <div className="card section-card">
              <div className="card-head"><div><h2>Data Insight</h2><div className="sub">Langzeitablage der Fahrzeuge und Zuordnungen</div></div>
                <div className="spacer" />
                <span className={`pill ${insight.verbunden ? 'ok' : insight.konfiguriert ? 'err' : 'muted'}`}>
                  {insight.verbunden ? 'Verbunden' : insight.konfiguriert ? 'Nicht verbunden' : 'Nicht eingerichtet'}
                </span>
              </div>
              <div className="card-body">
                {insight.grund ? <div className="kv-row"><span className="k">Grund</span><span className="v err">{insight.grund}</span></div> : null}
                <div className="kv-row"><span className="k">Letzter Abgleich</span><span className="v">{fmtZeit(insight.letzter_abgleich)}</span></div>
                <div className="kv-row"><span className="k">Noch zu übertragen</span>
                  <span className={`v${status.postausgang.warnung ? ' warn' : ''}`}>
                    {status.postausgang.eintraege}{status.postausgang.aeltester ? ` (ältester ${fmtZeit(status.postausgang.aeltester)})` : ''}
                  </span>
                </div>
                {status.postausgang.warnung ? (
                  <p className="hint-box">Seit über 25 Tagen nicht übertragen. Nach 30 Tagen bleibt je Fahrzeug und Merkmal nur der neueste Stand.</p>
                ) : null}
                {insight.verworfen.map((entry) => (
                  <div className="kv-row" key={`${entry.id}-${entry.erstellt}`}>
                    <span className="k">Abgelehnt: {entry.art} {entry.id}</span><span className="v err">{entry.grund}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="card section-card">
              <div className="card-head"><div><h2>Ladepunkte</h2><div className="sub">Wallboxen mit Anbindung „Über EVMS“</div></div>
                <div className="spacer" /><Link className="btn btn-ghost" to="/ladepunkte">Verwalten</Link></div>
              <div className="card-body">
                {!punkte?.hems_erreichbar ? <p className="hint-box">HEMS-Schnittstelle nicht lesbar – läuft das Add-on Skytech HEMS?</p> : null}
                {punkte?.hems_erreichbar && punkte.ladepunkte.length === 0
                  ? <p className="hint-box">Im HEMS ist noch keine Wallbox mit Anbindung „Über EVMS“ eingerichtet.</p> : null}
                {status.home_assistant === false ? <p className="hint-box">Home Assistant antwortet nicht – die Ladevermittlung pausiert.</p> : null}
                {punkte?.ladepunkte.map((punkt) => (
                  <div className="kv-row" key={punkt.prefix}>
                    <span className="k mono">{punkt.prefix}</span>
                    <span className="v">
                      {!punkt.anschluss ? 'nicht verknüpft'
                        : !punkt.live ? 'wartet'
                          : `${punkt.live.zuordnung_art === 'fahrzeug' ? punkt.live.fahrzeug_name : punkt.live.zuordnung_art === 'gast' ? 'Gast' : 'kein Fahrzeug'} · ${punkt.live.budget_w} W`}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </>
        ) : null}
      </div>
    </>
  )
}
