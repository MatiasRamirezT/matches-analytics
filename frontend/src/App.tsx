import { useEffect, useState } from 'react'
import { Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import CatalogPage from './features/catalogs/CatalogPage'
import MatchPage from './features/matches/MatchPage'
import { OwnerContext, setOwnerToken } from './api/owner'
import OwnerAccess from './features/owner/OwnerAccess'
import ComparisonPage from './features/analytics/ComparisonPage'
import './App.css'

const pages = [
  { path: '/', label: 'Comparaciones', title: 'Comparar equipos', content: <ComparisonPage /> },
  { path: '/equipos', label: 'Equipos', title: 'Equipos', content: <CatalogPage kind="teams" /> },
  { path: '/competiciones', label: 'Competiciones', title: 'Competiciones', content: <CatalogPage kind="competitions" /> },
  { path: '/partidos', label: 'Partidos', title: 'Partidos', content: <MatchPage /> },
]

function PageHeading({ title }: { title: string }) {
  return (
    <header className="page-heading">
      <h1>{title}</h1>
      <div className="pitch" aria-hidden="true"><i /></div>
    </header>
  )
}

export default function App() {
  const [owner, setOwner] = useState(false)
  const cache = useQueryClient()
  const navigate = useNavigate()
  function changeSession(token: string) {
    setOwnerToken(token)
    cache.clear()
    setOwner(Boolean(token))
    navigate(token ? '/equipos' : '/', { replace: true })
  }
  const { pathname } = useLocation()
  const [theme, setTheme] = useState<'dark' | 'light'>(() => {
    try { return localStorage.getItem('matches-theme') === 'light' ? 'light' : 'dark' }
    catch { return 'dark' }
  })

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#090909' : '#f8f5ee')
    try { localStorage.setItem('matches-theme', theme) } catch { /* Tema válido para esta sesión. */ }
  }, [theme])

  useEffect(() => {
    const heading = document.querySelector('h1')
    if (heading) document.title = heading.textContent + ' · Matches Analytics'
  }, [pathname])

  return (
    <OwnerContext.Provider value={owner}><div className="shell">
      <a className="skip-link" href="#contenido" onClick={event => { event.preventDefault(); document.getElementById('contenido')?.focus() }}>Saltar al contenido</a>
      <aside className="sidebar">
        <Link to="/" className="brand">
          <span className="monogram" aria-hidden="true">MA</span>
          <span>Matches Analytics</span>
        </Link>
        <nav aria-label="Principal">
          {pages.map(page => (
            <NavLink key={page.path} to={page.path} end>{page.label}</NavLink>
          ))}
        </nav>
        {owner && <button className="theme-toggle" onClick={() => changeSession('')}>Salir de edición</button>}
        <button className="theme-toggle" aria-pressed={theme === 'light'}
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
          <span className="theme-dot" aria-hidden="true" /> Tema claro
        </button>
      </aside>
      <main id="contenido" tabIndex={-1}>
        <Routes key={owner ? 'owner' : 'visitor'}>
          <Route path="/comparaciones" element={<Navigate to="/" replace />} />
          <Route path="/propietariologin" element={owner ? <Navigate to="/equipos" replace /> :
            <><PageHeading title="Acceso del propietario" /><OwnerAccess onLogin={changeSession} /></>} />
          {pages.map(page => (
            <Route key={page.path} path={page.path} element={
              <>
                <PageHeading title={page.title} />
                {page.content}
              </>
            } />
          ))}
          <Route path="*" element={
            <><PageHeading title="Página no encontrada" /><Link className="back-link" to="/">Volver al inicio</Link></>
          } />
        </Routes>
      </main>
    </div></OwnerContext.Provider>
  )
}
