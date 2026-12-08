import { Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { Auswertung } from './pages/Auswertung'
import { Fahrzeuge } from './pages/Fahrzeuge'
import { Ladepunkte } from './pages/Ladepunkte'
import { Merkmale } from './pages/Merkmale'
import { Plaetze } from './pages/Plaetze'
import { Uebersicht } from './pages/Uebersicht'

/* Ausschließlich die Routentabelle. */
export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Uebersicht />} />
        <Route path="/fahrzeuge" element={<Fahrzeuge />} />
        <Route path="/merkmale" element={<Merkmale />} />
        <Route path="/plaetze" element={<Plaetze />} />
        <Route path="/ladepunkte" element={<Ladepunkte />} />
        <Route path="/auswertung" element={<Auswertung />} />
        <Route path="*" element={<div className="content"><div className="empty">Seite nicht gefunden.</div></div>} />
      </Route>
    </Routes>
  )
}
