import { useEffect, useState } from 'react'
import { Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import WorkspaceCatalog from './features/workspaces/WorkspaceCatalog'
import './App.css'

const pages = [
  { path: '/', label: 'Inicio', title: 'Espacios de trabajo', pending: '' },
  { path: '/equipos', label: 'Equipos', title: 'Equipos', pending: 'El registro de equipos y sus escudos estará disponible en la fase 2.' },
  { path: '/competiciones', label: 'Competiciones', title: 'Competiciones', pending: 'La gestión de competiciones estará disponible en la fase 2.' },
  { path: '/partidos', label: 'Partidos', title: 'Partidos', pending: 'El registro de partidos y estadísticas estará disponible en la fase 3.' },
  { path: '/comparaciones', label: 'Comparaciones', title: 'Comparar equipos', pending: 'La comparación de promedios como local y visitante estará disponible en la fase 5.' },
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
    <div className="shell">
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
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
        <button className="theme-toggle" aria-pressed={theme === 'light'}
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
          <span className="theme-dot" aria-hidden="true" /> Tema claro
        </button>
      </aside>
      <main id="contenido" tabIndex={-1}>
        <Routes>
          {pages.map(page => (
            <Route key={page.path} path={page.path} element={
              <>
                <PageHeading title={page.title} />
                {page.pending
                  ? <section className="panel pending"><h2>En desarrollo</h2><p>{page.pending}</p></section>
                  : <WorkspaceCatalog />}
              </>
            } />
          ))}
          <Route path="*" element={
            <><PageHeading title="Página no encontrada" /><Link className="back-link" to="/">Volver al inicio</Link></>
          } />
        </Routes>
      </main>
    </div>
  )
}
