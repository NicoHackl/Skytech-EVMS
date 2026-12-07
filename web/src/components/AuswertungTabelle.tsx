import type { AuswertungZeile } from '../types'

/* Eine Gruppe der Monatsauswertung: Energie, Herkunft und Kosten je Zeile. */

const kwh = (value: number | null) => (value == null ? '–' : `${value.toLocaleString('de-DE', { maximumFractionDigits: 2 })} kWh`)
const eur = (value: number | null) => (value == null ? '–' : value.toLocaleString('de-DE', { style: 'currency', currency: 'EUR' }))

export function AuswertungTabelle({ titel, spalte, zeilen, name }: {
  titel: string; spalte: string; zeilen: AuswertungZeile[]; name?: (gruppe: string) => string
}) {
  return (
    <div className="card section-card">
      <div className="card-head"><h2>{titel}</h2></div>
      {zeilen.length === 0 ? <div className="empty"><p>Keine Ladevorgänge in diesem Monat.</p></div> : (
        <div className="table-wrap">
          <table className="data readonly">
            <thead>
              <tr><th>{spalte}</th><th>Energie</th><th>PV</th><th>Speicher</th><th>Netz</th><th>Kosten dynamisch</th><th>Kosten Festpreis</th><th>Vorgänge</th></tr>
            </thead>
            <tbody>
              {zeilen.map((zeile) => (
                <tr key={zeile.gruppe}>
                  <td><span className="cell-title">{name ? name(zeile.gruppe) : zeile.gruppe}</span>
                    {zeile.bestimmbar === false ? <span className="cell-sub">Herkunft teilweise nicht bestimmbar</span> : null}</td>
                  <td>{kwh(zeile.energie_kwh)}</td><td>{kwh(zeile.pv_kwh)}</td><td>{kwh(zeile.speicher_kwh)}</td>
                  <td>{kwh(zeile.netz_kwh)}</td><td>{eur(zeile.kosten_dynamisch_eur)}</td><td>{eur(zeile.kosten_festpreis_eur)}</td>
                  <td>{zeile.vorgaenge}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
