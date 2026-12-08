import { useState, type ReactNode } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { AddonFoot } from './AddonFoot'
import { Icon } from './Icon'
import { ThemeSwitch } from './Theme'

/* App-Gerüst: Sidebar + Hauptspalte. Das Layout ist Elternroute mit <Outlet />. */

const navClass = ({ isActive }: { isActive: boolean }) => `nav-item${isActive ? ' active' : ''}`

export function Layout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const closeMobile = () => setMobileOpen(false)

  return (
    <div className="shell">
      {mobileOpen ? <button className="sidebar-backdrop" aria-label="Navigation schließen" onClick={closeMobile} /> : null}

      <aside className={`sidebar${mobileOpen ? ' open' : ''}`}>
        <div className="sidebar-brand">
          <span className="crest">EV</span>
          <div><b>Skytech EVMS</b><span>Fahrzeuge und Laden</span></div>
        </div>

        <nav className="nav" onClick={closeMobile}>
          <NavLink to="/" end className={navClass}><Icon name="dashboard" /><span>Übersicht</span></NavLink>
          <div className="nav-label">Verwaltung</div>
          <NavLink to="/fahrzeuge" className={navClass}><Icon name="car" /><span>Fahrzeuge</span></NavLink>
          <NavLink to="/merkmale" className={navClass}><Icon name="chip" /><span>Erkennungsmerkmale</span></NavLink>
          <NavLink to="/plaetze" className={navClass}><Icon name="parking" /><span>Fahrzeugplätze</span></NavLink>
          <NavLink to="/ladepunkte" className={navClass}><Icon name="evstation" /><span>Ladepunkte</span></NavLink>
          <div className="nav-label">Auswertung</div>
          <NavLink to="/auswertung" className={navClass}><Icon name="chart" /><span>Ladeenergie</span></NavLink>
        </nav>

        <AddonFoot />
      </aside>

      <main className="main">
        <button className="mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Navigation öffnen"><Icon name="menu" /></button>
        <Outlet />
      </main>
    </div>
  )
}

/** Klebrige Kopfzeile jeder Seite mit Theme-Schalter. */
export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="topbar">
      <div>
        <h1>{title}</h1>
        {subtitle ? <div className="sub">{subtitle}</div> : null}
      </div>
      <div className="spacer" />
      {actions}
      <ThemeSwitch />
    </div>
  )
}

/** Ein Formularfeld mit Label, Pflichtmarkierung, Hilfetext und Feldfehler. */
export function Field({ label, required, hint, error, wide, children }: {
  label: string; required?: boolean; hint?: string; error?: string; wide?: boolean; children: ReactNode
}) {
  return (
    <label className={`field${error ? ' invalid' : ''}${wide ? ' wide' : ''}`}>
      <span>{label}{required ? <em> *</em> : null}</span>
      {children}
      {error ? <small className="field-error">{error}</small> : hint ? <small>{hint}</small> : null}
    </label>
  )
}
