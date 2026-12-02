import { useQuery } from '@tanstack/react-query'
import { fetchWorkspaces } from '../../api/workspaces'

const dateFormat = new Intl.DateTimeFormat('es-CO', {
  dateStyle: 'long',
})

export default function WorkspaceCatalog() {
  const catalog = useQuery({
    queryKey: ['workspaces'],
    queryFn: ({ signal }) => fetchWorkspaces(signal),
  })

  return (
    <section className="panel catalog" aria-labelledby="catalog-title">
      <div className="catalog-heading flex items-baseline justify-between gap-4">
        <h2 id="catalog-title">Catálogo</h2>
        {catalog.data && <span>{catalog.data.length} {catalog.data.length === 1 ? 'espacio' : 'espacios'}</span>}
      </div>
      {catalog.isLoading && <p role="status">Cargando espacios…</p>}
      {catalog.isPaused && <p role="status">Esperando conexión…</p>}
      {catalog.isError && (
        <div className="notice" role="alert">
          <p>{catalog.data ? 'No se pudo actualizar el catálogo.' : 'No se pudo cargar el catálogo.'}</p>
          <button disabled={catalog.isFetching} onClick={() => void catalog.refetch()}>Reintentar</button>
        </div>
      )}
      {catalog.data?.length === 0 && <p role="status">Todavía no hay espacios de trabajo.</p>}
      {!!catalog.data?.length && (
        <ul>
          {catalog.data.map(workspace => (
            <li key={workspace.id}>
              <span className="initial" aria-hidden="true">{workspace.name.slice(0, 1).toUpperCase()}</span>
              <div>
                <strong>{workspace.name}</strong>
                <p>Creado el <time dateTime={workspace.created_at}>{dateFormat.format(new Date(workspace.created_at))}</time></p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
